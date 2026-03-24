"""Penalties application services."""

from __future__ import annotations

from typing import Any, Callable, TypeVar
from uuid import UUID, uuid4

from service_marketplace.common.clock import Clock, SystemClock
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.public import RevokeAssignmentCommand, RevokeAssignmentResult
from service_marketplace.modules.penalties.application.dto import (
    ApplyInactivityPenaltyCommand,
    ApplyInactivityPenaltyResult,
    ApplyPenaltyCommand,
    ApplyPenaltyResult,
    OutboundPenaltyEvent,
    PenaltyEventSnapshot,
    PenaltyRuleSnapshot,
    ProcessDueInactivityPenaltiesCommand,
    ProcessDueInactivityPenaltiesResult,
    ResolvePenaltyRuleCommand,
    ResolvePenaltyRuleResult,
    WaivePenaltyCommand,
    WaivePenaltyResult,
)
from service_marketplace.modules.penalties.application.penalty_application_contract import (
    DEFAULT_PENALTY_APPLICATION_CONTRACT,
    PenaltyApplicationContract,
)
from service_marketplace.modules.penalties.application.ports import (
    AuditPort,
    DispatchServicePort,
    InactivityPenaltyTargetReaderPort,
    OrdersServicePort,
    OutboundEventPort,
    PenaltiesUnitOfWorkFactory,
    PenaltyEventStorePort,
    PenaltyRuleStorePort,
    ReliabilityServicePort,
)
from service_marketplace.modules.penalties.domain.errors import (
    PenaltyAlreadyWaivedError,
    PenaltyEventConflictError,
    PenaltyEventNotFoundError,
    PenaltyRuleNotFoundError,
    PenaltyTargetMismatchError,
)
from service_marketplace.modules.penalties.domain.rule_resolution import (
    PenaltyRuleRecord,
    ResolvedPenaltyRule,
    require_inactivity_side_effects,
    resolve_penalty_rule,
)
from service_marketplace.modules.reliability.public import ApplyReliabilityDeltaCommand


T = TypeVar("T")


class PenaltiesService:
    def __init__(
        self,
        *,
        rule_store: PenaltyRuleStorePort,
        penalty_event_store: PenaltyEventStorePort,
        inactivity_target_reader: InactivityPenaltyTargetReaderPort,
        orders_service: OrdersServicePort,
        dispatch_service: DispatchServicePort,
        reliability_service: ReliabilityServicePort,
        audit: AuditPort,
        outbound_events: OutboundEventPort,
        uow_factory: PenaltiesUnitOfWorkFactory,
        contract: PenaltyApplicationContract | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._rule_store = rule_store
        self._penalty_event_store = penalty_event_store
        self._inactivity_target_reader = inactivity_target_reader
        self._orders_service = orders_service
        self._dispatch_service = dispatch_service
        self._reliability_service = reliability_service
        self._audit = audit
        self._outbound_events = outbound_events
        self._uow_factory = uow_factory
        self._contract = contract or DEFAULT_PENALTY_APPLICATION_CONTRACT
        self._clock = clock or SystemClock()

    def resolve_rule(
        self,
        command: ResolvePenaltyRuleCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ResolvePenaltyRuleResult:
        def operation(active_uow: UnitOfWork) -> ResolvePenaltyRuleResult:
            return ResolvePenaltyRuleResult(resolved_rule=self._resolve_rule(active_uow, command.rule_code))

        return self._run_in_uow(uow, operation)

    def apply_penalty(
        self,
        command: ApplyPenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyPenaltyResult:
        def operation(active_uow: UnitOfWork) -> ApplyPenaltyResult:
            resolved_rule = self._resolve_rule(active_uow, command.rule_code)
            self._assert_no_existing_event(
                active_uow,
                rule_code=resolved_rule.rule_code,
                order_id=command.order_id,
                order_assignment_id=command.order_assignment_id,
            )
            penalty_event = self._build_penalty_event(
                order_id=command.order_id,
                master_profile_id=command.master_profile_id,
                order_assignment_id=command.order_assignment_id,
                resolved_rule=resolved_rule,
                applied_at=command.applied_at,
            )
            if self._contract.append_penalty_event_before_reliability_update:
                self._penalty_event_store.add(active_uow, penalty_event)
            self._apply_reliability_delta(
                active_uow,
                resolved_rule=resolved_rule,
                penalty_event=penalty_event,
                applied_at=command.applied_at,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
            )
            self._write_audit(
                active_uow,
                event_name="penalty.applied",
                aggregate_id=penalty_event.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            self._outbound_events.enqueue(
                active_uow,
                OutboundPenaltyEvent(
                    event_type="penalty.applied",
                    aggregate_type="penalty_event",
                    channel="telegram",
                    recipient_ref=f"master_profile:{penalty_event.master_profile_id}",
                    aggregate_id=penalty_event.id,
                    payload={"order_id": str(command.order_id), "rule_code": resolved_rule.rule_code},
                ),
            )
            return ApplyPenaltyResult(penalty_event=penalty_event, resolved_rule=resolved_rule)

        return self._run_in_uow(uow, operation)

    def apply_inactivity_penalty(
        self,
        command: ApplyInactivityPenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyInactivityPenaltyResult:
        def operation(active_uow: UnitOfWork) -> ApplyInactivityPenaltyResult:
            resolved_rule = self._resolve_single_inactivity_rule(active_uow)
            if self._contract.require_inactivity_rule_to_revoke_assignment or self._contract.require_inactivity_rule_to_reopen_order:
                require_inactivity_side_effects(resolved_rule)
            order = self._orders_service.get_order(
                command.order_id,
                for_update=self._contract.requires_order_lock,
                uow=active_uow,
            )
            assignment = self._dispatch_service.get_active_assignment(
                command.order_id,
                for_update=self._contract.requires_assignment_lock,
                uow=active_uow,
            )
            if assignment is None or assignment.id != command.assignment_id:
                raise PenaltyTargetMismatchError("The active assignment no longer matches the inactivity penalty target.")
            if order.assigned_master_profile_id != assignment.master_profile_id:
                raise PenaltyTargetMismatchError("The active order/master assignment pair is no longer consistent.")
            if self._contract.recheck_inactivity_deadline_in_transaction:
                if order.next_master_action_due_at is None or command.applied_at < order.next_master_action_due_at:
                    raise PenaltyTargetMismatchError("The order is not overdue for inactivity penalty application.")
            self._assert_no_existing_event(
                active_uow,
                rule_code=resolved_rule.rule_code,
                order_id=command.order_id,
                order_assignment_id=assignment.id,
            )
            penalty_event = self._build_penalty_event(
                order_id=command.order_id,
                master_profile_id=assignment.master_profile_id,
                order_assignment_id=assignment.id,
                resolved_rule=resolved_rule,
                applied_at=command.applied_at,
            )
            if self._contract.append_penalty_event_before_reliability_update:
                self._penalty_event_store.add(active_uow, penalty_event)
            if self._contract.apply_reliability_delta_before_assignment_side_effects:
                self._apply_reliability_delta(
                    active_uow,
                    resolved_rule=resolved_rule,
                    penalty_event=penalty_event,
                    applied_at=command.applied_at,
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                )
            revocation_result: RevokeAssignmentResult | None = None
            if resolved_rule.revokes_assignment:
                revocation_result = self._dispatch_service.revoke_assignment(
                    RevokeAssignmentCommand(
                        order_id=command.order_id,
                        assignment_id=assignment.id,
                        revoked_at=command.applied_at,
                        reason="revoked_inactivity",
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    ),
                    uow=active_uow,
                )
            self._write_audit(
                active_uow,
                event_name="penalty.inactivity_applied",
                aggregate_id=penalty_event.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            self._outbound_events.enqueue(
                active_uow,
                OutboundPenaltyEvent(
                    event_type="penalty.inactivity_applied",
                    aggregate_type="penalty_event",
                    channel="telegram",
                    recipient_ref=f"master_profile:{penalty_event.master_profile_id}",
                    aggregate_id=penalty_event.id,
                    payload={"order_id": str(command.order_id), "rule_code": resolved_rule.rule_code},
                ),
            )
            return ApplyInactivityPenaltyResult(
                penalty_event=penalty_event,
                resolved_rule=resolved_rule,
                revocation_result=revocation_result,
            )

        return self._run_in_uow(uow, operation)

    def process_due_inactivity_penalties(
        self,
        command: ProcessDueInactivityPenaltiesCommand,
    ) -> ProcessDueInactivityPenaltiesResult:
        processed_at = command.processed_at or self._clock.now()
        targets = self._inactivity_target_reader.list_due_targets(
            None,
            due_before=processed_at,
            limit=command.limit,
        )
        penalty_event_ids: list[UUID] = []
        skipped_count = 0
        for target in targets:
            try:
                result = self.apply_inactivity_penalty(
                    ApplyInactivityPenaltyCommand(
                        order_id=target.order_id,
                        assignment_id=target.assignment_id,
                        applied_at=processed_at,
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    )
                )
            except (PenaltyEventConflictError, PenaltyTargetMismatchError):
                skipped_count += 1
                continue
            penalty_event_ids.append(result.penalty_event.id)
        return ProcessDueInactivityPenaltiesResult(
            scanned_targets=len(targets),
            applied_count=len(penalty_event_ids),
            skipped_count=skipped_count,
            penalty_event_ids=tuple(penalty_event_ids),
        )

    def waive_penalty(
        self,
        command: WaivePenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> WaivePenaltyResult:
        def operation(active_uow: UnitOfWork) -> WaivePenaltyResult:
            penalty_event = self._penalty_event_store.get(
                active_uow,
                command.penalty_event_id,
                for_update=True,
            )
            if penalty_event is None:
                raise PenaltyEventNotFoundError(f"Penalty event {command.penalty_event_id} was not found.")
            if penalty_event.waived_at is not None:
                raise PenaltyAlreadyWaivedError(
                    f"Penalty event {command.penalty_event_id} has already been waived."
                )
            updated_event = self._penalty_event_store.waive(
                active_uow,
                penalty_event_id=command.penalty_event_id,
                waived_at=command.waived_at,
                waive_reason=command.reason,
            )
            reliability_delta = self._extract_reliability_delta(updated_event)
            if reliability_delta != 0:
                self._reliability_service.apply_delta(
                    ApplyReliabilityDeltaCommand(
                        master_profile_id=updated_event.master_profile_id,
                        source_type="penalty_waiver",
                        source_id=str(updated_event.id),
                        delta=-reliability_delta,
                        note=updated_event.rule_code,
                        recorded_at=command.waived_at,
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                    ),
                    uow=active_uow,
                )
            payload = {"reason": command.reason}
            if command.event_payload:
                payload.update(dict(command.event_payload))
            self._write_audit(
                active_uow,
                event_name="penalty.waived",
                aggregate_id=updated_event.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=payload,
            )
            return WaivePenaltyResult(penalty_event=updated_event)

        return self._run_in_uow(uow, operation)

    def _resolve_rule(self, active_uow: UnitOfWork, rule_code: str) -> ResolvedPenaltyRule:
        stored_rule = self._rule_store.get_by_code(active_uow, rule_code)
        if stored_rule is None:
            raise PenaltyRuleNotFoundError(f"Penalty rule {rule_code} was not found.")
        return resolve_penalty_rule(self._as_rule_record(stored_rule))

    def _resolve_single_inactivity_rule(self, active_uow: UnitOfWork) -> ResolvedPenaltyRule:
        stored_rule = self._rule_store.get_single_active_inactivity_rule(active_uow)
        return resolve_penalty_rule(self._as_rule_record(stored_rule))

    def _as_rule_record(self, stored_rule: PenaltyRuleSnapshot) -> PenaltyRuleRecord:
        return PenaltyRuleRecord(
            id=stored_rule.id,
            rule_code=stored_rule.rule_code,
            is_active=stored_rule.is_active,
            description=stored_rule.description,
            threshold_minutes=stored_rule.threshold_minutes,
            reliability_delta=stored_rule.reliability_delta,
            config_json=stored_rule.config_json,
        )

    def _assert_no_existing_event(
        self,
        active_uow: UnitOfWork,
        *,
        rule_code: str,
        order_id,
        order_assignment_id,
    ) -> None:
        existing = self._penalty_event_store.find_existing(
            active_uow,
            rule_code=rule_code,
            order_id=order_id,
            order_assignment_id=order_assignment_id,
        )
        if existing is not None:
            raise PenaltyEventConflictError("This penalty rule has already been applied to the current target.")

    def _build_penalty_event(
        self,
        *,
        order_id,
        master_profile_id,
        order_assignment_id,
        resolved_rule: ResolvedPenaltyRule,
        applied_at,
    ) -> PenaltyEventSnapshot:
        rule_snapshot_json: dict[str, Any] = {
            "rule_id": str(resolved_rule.rule_id),
            "rule_code": resolved_rule.rule_code,
            "threshold_minutes": resolved_rule.threshold_minutes,
            "reliability_delta": resolved_rule.reliability_delta,
            "revokes_assignment": resolved_rule.revokes_assignment,
            "reopens_order": resolved_rule.reopens_order,
            "flags_admin_visibility": resolved_rule.flags_admin_visibility,
            "config_json": dict(resolved_rule.config_json),
        }
        return PenaltyEventSnapshot(
            id=uuid4(),
            penalty_rule_id=resolved_rule.rule_id if self._contract.persist_rule_snapshot_with_event else None,
            order_id=order_id,
            master_profile_id=master_profile_id,
            order_assignment_id=order_assignment_id,
            rule_code=resolved_rule.rule_code,
            rule_snapshot_json=rule_snapshot_json,
            created_at=applied_at,
        )

    def _apply_reliability_delta(
        self,
        active_uow: UnitOfWork,
        *,
        resolved_rule: ResolvedPenaltyRule,
        penalty_event: PenaltyEventSnapshot,
        applied_at,
        actor_type: str,
        actor_ref: str | None,
    ) -> None:
        if resolved_rule.reliability_delta == 0:
            return
        self._reliability_service.apply_delta(
            ApplyReliabilityDeltaCommand(
                master_profile_id=penalty_event.master_profile_id,
                source_type="penalty_event",
                source_id=str(penalty_event.id),
                delta=resolved_rule.reliability_delta,
                note=resolved_rule.rule_code,
                recorded_at=applied_at,
                actor_type=actor_type,
                actor_ref=actor_ref,
            ),
            uow=active_uow,
        )

    @staticmethod
    def _extract_reliability_delta(penalty_event: PenaltyEventSnapshot) -> int:
        if penalty_event.rule_snapshot_json is None:
            return 0
        raw_delta = penalty_event.rule_snapshot_json.get("reliability_delta")
        if raw_delta in (None, ""):
            return 0
        return int(raw_delta)

    def _write_audit(
        self,
        active_uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_id,
        actor_type: str | None,
        actor_ref: str | None,
        payload,
    ) -> None:
        self._audit.write(
            active_uow,
            event_name=event_name,
            aggregate_type="penalty_event",
            aggregate_id=aggregate_id,
            actor_type=actor_type,
            actor_ref=actor_ref,
            payload=payload,
        )

    def _run_in_uow(self, uow: UnitOfWork | None, operation: Callable[[UnitOfWork], T]) -> T:
        if uow is not None:
            return operation(uow)
        with self._uow_factory() as managed_uow:
            try:
                result = operation(managed_uow)
            except Exception:
                managed_uow.rollback()
                raise
            managed_uow.commit()
            return result
