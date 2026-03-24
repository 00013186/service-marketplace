"""Dispatch application service foundation."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from service_marketplace.common.clock import Clock
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.application.acceptance_contract import AcceptanceContract, DEFAULT_ACCEPTANCE_CONTRACT
from service_marketplace.modules.dispatch.application.dto import (
    AcceptOfferCommand,
    AcceptOfferResult,
    AssignmentCreation,
    DispatchBatchCommand,
    DispatchBatchResult,
    DueOfferBatchSnapshot,
    OrderAssignmentSnapshot,
    OfferCreation,
    OutboundDispatchEvent,
    ProcessDueOfferExpiriesCommand,
    ProcessDueOfferExpiriesResult,
    RevokeAssignmentCommand,
    RevokeAssignmentResult,
)
from service_marketplace.modules.dispatch.application.ports import (
    AssignmentDeadlinePort,
    AssignmentStorePort,
    AuditPort,
    DispatchUnitOfWorkFactory,
    EligibleMasterReaderPort,
    OfferExpiryPolicyPort,
    OfferStorePort,
    OrdersServicePort,
    OutboundEventPort,
)
from service_marketplace.modules.dispatch.domain.batching import select_next_batch
from service_marketplace.modules.dispatch.domain.eligibility import DispatchContext, filter_eligible_candidates, is_candidate_eligible
from service_marketplace.modules.dispatch.domain.errors import (
    AssignmentConflictError,
    AssignmentNotFoundError,
    MasterNotEligibleError,
    NoEligibleMastersError,
    OfferNotAvailableError,
)
from service_marketplace.modules.dispatch.domain.ranking import rank_candidates
from service_marketplace.modules.orders.public import AssignMasterCommand, ExpireOrderCommand, ReopenAfterRevocationCommand


class DispatchService:
    def __init__(
        self,
        *,
        orders_service: OrdersServicePort,
        candidate_reader: EligibleMasterReaderPort,
        offer_store: OfferStorePort,
        assignment_store: AssignmentStorePort,
        assignment_deadline_port: AssignmentDeadlinePort,
        offer_expiry_policy_port: OfferExpiryPolicyPort,
        audit_port: AuditPort,
        outbound_event_port: OutboundEventPort,
        uow_factory: DispatchUnitOfWorkFactory,
        clock: Clock,
        acceptance_contract: AcceptanceContract = DEFAULT_ACCEPTANCE_CONTRACT,
    ) -> None:
        self._orders_service = orders_service
        self._candidate_reader = candidate_reader
        self._offer_store = offer_store
        self._assignment_store = assignment_store
        self._assignment_deadline_port = assignment_deadline_port
        self._offer_expiry_policy_port = offer_expiry_policy_port
        self._audit_port = audit_port
        self._outbound_event_port = outbound_event_port
        self._uow_factory = uow_factory
        self._clock = clock
        self._acceptance_contract = acceptance_contract

    def dispatch_initial_batch(
        self,
        command: DispatchBatchCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> DispatchBatchResult:
        return self._dispatch_batch(command, uow=uow)

    def dispatch_next_batch(
        self,
        command: DispatchBatchCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> DispatchBatchResult:
        return self._dispatch_batch(command, uow=uow)

    def process_due_offer_expiries(
        self,
        command: ProcessDueOfferExpiriesCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ProcessDueOfferExpiriesResult:
        processed_at = command.processed_at or self._clock.now()
        due_batches = self._offer_store.list_due_batches(uow, due_before=processed_at, limit=command.limit)
        skipped_batches = 0
        expired_order_ids: list[UUID] = []
        redispatched_order_ids: list[UUID] = []
        for batch in due_batches:
            outcome = self._expire_due_batch(
                batch,
                processed_at=processed_at,
                batch_size=command.batch_size,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
                uow=uow,
            )
            if outcome == "skipped":
                skipped_batches += 1
            elif outcome == "expired":
                expired_order_ids.append(batch.order_id)
            elif outcome == "redispatched":
                redispatched_order_ids.append(batch.order_id)
        return ProcessDueOfferExpiriesResult(
            processed_batches=len(due_batches),
            skipped_batches=skipped_batches,
            expired_order_ids=tuple(expired_order_ids),
            redispatched_order_ids=tuple(redispatched_order_ids),
        )

    def get_active_assignment(
        self,
        order_id,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> OrderAssignmentSnapshot | None:
        return self._assignment_store.get_active_by_order(uow, order_id, for_update=for_update)

    def accept_offer(
        self,
        command: AcceptOfferCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> AcceptOfferResult:
        def operation(active_uow: UnitOfWork) -> AcceptOfferResult:
            order = self._orders_service.get_order(command.order_id, for_update=True, uow=active_uow)
            if order.status.value != self._acceptance_contract.required_order_status:
                raise OfferNotAvailableError(
                    f"Order {command.order_id} is not open for offers."
                )

            offer = self._offer_store.get(active_uow, command.offer_id, for_update=True)
            if offer is None or offer.order_id != command.order_id:
                raise OfferNotAvailableError(f"Offer not available: {command.offer_id}")
            if offer.master_profile_id != command.master_profile_id:
                raise OfferNotAvailableError(
                    f"Offer {command.offer_id} does not belong to master {command.master_profile_id}."
                )
            if offer.status != self._acceptance_contract.required_offer_status:
                raise OfferNotAvailableError(
                    f"Offer {command.offer_id} is not pending."
                )

            if self._assignment_store.get_active_by_order(active_uow, command.order_id, for_update=True) is not None:
                raise AssignmentConflictError(
                    f"Order {command.order_id} already has an active assignment."
                )
            if self._assignment_store.get_active_by_master(active_uow, command.master_profile_id, for_update=True) is not None:
                raise AssignmentConflictError(
                    f"Master {command.master_profile_id} already has an active assignment."
                )

            context = DispatchContext(
                order_id=order.id,
                service_category_id=order.service_category_id,
                service_area_id=order.service_area_id,
            )
            candidates = tuple(
                self._candidate_reader.list_candidates(
                    active_uow,
                    service_category_id=order.service_category_id,
                    service_area_id=order.service_area_id,
                    excluded_master_ids=frozenset(),
                )
            )
            candidate = next(
                (item for item in candidates if item.master_profile_id == command.master_profile_id),
                None,
            )
            if candidate is None or not is_candidate_eligible(context, candidate):
                raise MasterNotEligibleError(
                    f"Master {command.master_profile_id} is not eligible for order {command.order_id}."
                )

            next_master_action_due_at = self._assignment_deadline_port.resolve_next_master_action_due_at(
                accepted_at=command.accepted_at,
                uow=active_uow,
            )

            assignment = self._assignment_store.create(
                active_uow,
                AssignmentCreation(
                    order_id=command.order_id,
                    master_profile_id=command.master_profile_id,
                    assigned_at=command.accepted_at,
                    status=self._acceptance_contract.winning_assignment_status,
                ),
            )
            accepted_offer = self._offer_store.mark_accepted(
                active_uow,
                command.offer_id,
                responded_at=command.accepted_at,
            )
            updated_order = self._orders_service.assign_master(
                AssignMasterCommand(
                    order_id=command.order_id,
                    master_profile_id=command.master_profile_id,
                    assigned_at=command.accepted_at,
                    next_master_action_due_at=next_master_action_due_at,
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    event_payload=command.event_payload,
                ),
                uow=active_uow,
            )
            if self._acceptance_contract.close_other_offers_after_winner:
                self._offer_store.close_other_open_offers(
                    active_uow,
                    order_id=command.order_id,
                    winner_offer_id=command.offer_id,
                    closed_at=command.accepted_at,
                    closed_status=self._acceptance_contract.losing_offer_status,
                )
            self._audit_port.write(
                active_uow,
                event_name="offer_accepted",
                aggregate_type="dispatch",
                aggregate_id=command.order_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return AcceptOfferResult(
                order=updated_order,
                accepted_offer=accepted_offer,
                assignment=assignment,
            )

        return self._run_in_uow(operation, uow=uow)

    def revoke_assignment(
        self,
        command: RevokeAssignmentCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RevokeAssignmentResult:
        def operation(active_uow: UnitOfWork) -> RevokeAssignmentResult:
            assignment = self._assignment_store.revoke(
                active_uow,
                command.assignment_id,
                revoked_at=command.revoked_at,
                revoked_reason=command.reason,
            )
            if assignment.order_id != command.order_id:
                raise AssignmentNotFoundError(
                    f"Assignment {command.assignment_id} does not belong to order {command.order_id}."
                )
            updated_order = self._orders_service.reopen_after_assignment_revocation(
                ReopenAfterRevocationCommand(
                    order_id=command.order_id,
                    reopened_at=command.revoked_at,
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    event_payload=command.event_payload,
                ),
                uow=active_uow,
            )
            self._audit_port.write(
                active_uow,
                event_name="assignment_revoked",
                aggregate_type="dispatch",
                aggregate_id=command.order_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload={"reason": command.reason, **dict(command.event_payload or {})},
            )
            return RevokeAssignmentResult(order=updated_order, assignment=assignment)

        return self._run_in_uow(operation, uow=uow)

    def _dispatch_batch(
        self,
        command: DispatchBatchCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> DispatchBatchResult:
        def operation(active_uow: UnitOfWork) -> DispatchBatchResult:
            order = self._orders_service.get_order(command.order_id, uow=active_uow)
            if order.status.value != self._acceptance_contract.required_order_status:
                raise OfferNotAvailableError(
                    f"Order {command.order_id} is not open for dispatch."
                )
            excluded_master_ids = self._offer_store.list_master_ids_for_order(active_uow, order.id)
            context = DispatchContext(
                order_id=order.id,
                service_category_id=order.service_category_id,
                service_area_id=order.service_area_id,
            )
            candidates = tuple(
                self._candidate_reader.list_candidates(
                    active_uow,
                    service_category_id=order.service_category_id,
                    service_area_id=order.service_area_id,
                    excluded_master_ids=excluded_master_ids,
                )
            )
            eligible = filter_eligible_candidates(context, candidates)
            ranked = rank_candidates(eligible)
            selected = select_next_batch(
                ranked,
                batch_size=command.batch_size,
            )
            if not selected:
                raise NoEligibleMastersError(
                    f"No eligible masters remain for order {command.order_id}."
                )

            batch_no = self._offer_store.next_batch_no(active_uow, command.order_id)
            offered_at = command.offered_at or self._clock.now()
            expires_at = self._offer_expiry_policy_port.resolve_offer_expires_at(
                offered_at=offered_at,
                uow=active_uow,
            )
            offers = self._offer_store.create_offers(
                active_uow,
                tuple(
                    OfferCreation(
                        order_id=command.order_id,
                        master_profile_id=candidate.master_profile_id,
                        dispatch_batch_no=batch_no,
                        offered_at=offered_at,
                        expires_at=expires_at,
                    )
                    for candidate in selected
                ),
            )
            self._audit_port.write(
                active_uow,
                event_name="dispatch_batch_created",
                aggregate_type="dispatch",
                aggregate_id=command.order_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            for offer in offers:
                self._outbound_event_port.enqueue(
                    active_uow,
                    OutboundDispatchEvent(
                        event_type="dispatch.offer_created",
                        aggregate_type="dispatch_offer",
                        channel="telegram",
                        recipient_ref=f"master_profile:{offer.master_profile_id}",
                        aggregate_id=offer.id,
                        payload={"order_id": str(command.order_id)},
                    ),
                )
            return DispatchBatchResult(
                order_id=command.order_id,
                batch_no=batch_no,
                selected_candidates=selected,
                offers=offers,
            )

        return self._run_in_uow(operation, uow=uow)

    def _expire_due_batch(
        self,
        batch: DueOfferBatchSnapshot,
        *,
        processed_at,
        batch_size: int,
        actor_type: str,
        actor_ref: str | None,
        event_payload,
        uow: UnitOfWork | None,
    ) -> str:
        def operation(active_uow: UnitOfWork) -> str:
            order = self._orders_service.get_order(batch.order_id, for_update=True, uow=active_uow)
            if order.status.value != self._acceptance_contract.required_order_status:
                return "skipped"
            expired_offers = self._offer_store.expire_due_batch(
                active_uow,
                order_id=batch.order_id,
                dispatch_batch_no=batch.dispatch_batch_no,
                due_before=processed_at,
                expired_at=processed_at,
            )
            if not expired_offers:
                return "skipped"
            payload = {
                "dispatch_batch_no": batch.dispatch_batch_no,
                "expired_offer_count": len(expired_offers),
                **dict(event_payload or {}),
            }
            self._audit_port.write(
                active_uow,
                event_name="dispatch_batch_expired",
                aggregate_type="dispatch",
                aggregate_id=batch.order_id,
                actor_type=actor_type,
                actor_ref=actor_ref,
                payload=payload,
            )
            try:
                self._dispatch_batch(
                    DispatchBatchCommand(
                        order_id=batch.order_id,
                        batch_size=batch_size,
                        offered_at=processed_at,
                        actor_type=actor_type,
                        actor_ref=actor_ref,
                        event_payload=event_payload,
                    ),
                    uow=active_uow,
                )
            except NoEligibleMastersError:
                self._orders_service.expire_order(
                    ExpireOrderCommand(
                        order_id=batch.order_id,
                        expired_at=processed_at,
                        actor_type=actor_type,
                        actor_ref=actor_ref,
                        event_payload=payload,
                    ),
                    uow=active_uow,
                )
                return "expired"
            return "redispatched"

        return self._run_in_uow(operation, uow=uow)

    def _run_in_uow(self, operation: Callable[[UnitOfWork], object], *, uow: UnitOfWork | None):
        if uow is not None:
            return operation(uow)

        with self._uow_factory() as active_uow:
            try:
                result = operation(active_uow)
            except Exception:
                active_uow.rollback()
                raise
            active_uow.commit()
            return result
