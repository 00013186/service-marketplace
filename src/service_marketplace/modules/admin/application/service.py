"""Admin orchestration service."""

from __future__ import annotations

from service_marketplace.common.errors import ValidationError
from service_marketplace.modules.admin.application.dto import (
    AdminApplyPenaltyCommand,
    AdminForceCancelOrderCommand,
    AdminForceReopenOrderCommand,
    AdminMasterLifecycleResult,
    AdminModerateReviewCommand,
    AdminOrderOverrideResult,
    AdminPenaltyApplyResult,
    AdminPenaltyWaiverResult,
    AdminReassignOrderCommand,
    AdminReassignOrderResult,
    AdminReviewModerationResult,
    AdminSetMasterLifecycleCommand,
    AdminWaivePenaltyCommand,
)
from service_marketplace.modules.admin.application.ports import (
    AdminQueryPort,
    AdminUnitOfWorkFactory,
    AuditTimelineQueryPort,
    ClockPort,
    DispatchServicePort,
    MastersServicePort,
    OrdersServicePort,
    PenaltiesServicePort,
    ReviewsServicePort,
)
from service_marketplace.modules.admin.queries.dto import (
    ListMasterCasesQuery,
    ListOrderCasesQuery,
    ListPenaltyCasesQuery,
    ListReviewCasesQuery,
)
from service_marketplace.modules.audit.queries.dto import AuditTimelineQuery
from service_marketplace.modules.dispatch.public import DispatchBatchCommand, RevokeAssignmentCommand
from service_marketplace.modules.masters.application.dto import SetMasterLifecycleCommand
from service_marketplace.modules.orders.application.dto import ForceCancelOrderCommand, ForceReopenOrderCommand
from service_marketplace.modules.penalties.application.dto import ApplyPenaltyCommand, WaivePenaltyCommand
from service_marketplace.modules.reviews.application.dto import ModerateReviewCommand


class AdminService:
    def __init__(
        self,
        *,
        masters_service: MastersServicePort,
        reviews_service: ReviewsServicePort,
        penalties_service: PenaltiesServicePort,
        orders_service: OrdersServicePort,
        dispatch_service: DispatchServicePort,
        audit_timeline_query: AuditTimelineQueryPort,
        admin_query: AdminQueryPort,
        uow_factory: AdminUnitOfWorkFactory,
        clock: ClockPort,
    ) -> None:
        self._masters_service = masters_service
        self._reviews_service = reviews_service
        self._penalties_service = penalties_service
        self._orders_service = orders_service
        self._dispatch_service = dispatch_service
        self._audit_timeline_query = audit_timeline_query
        self._admin_query = admin_query
        self._uow_factory = uow_factory
        self._clock = clock

    def set_master_lifecycle(self, command: AdminSetMasterLifecycleCommand) -> AdminMasterLifecycleResult:
        result = self._masters_service.set_lifecycle_status(
            SetMasterLifecycleCommand(
                master_profile_id=command.master_profile_id,
                target_status=command.target_status,
                actor_type="admin",
                actor_ref=command.actor_ref,
                reason=command.reason,
                event_payload=command.event_payload,
            )
        )
        return AdminMasterLifecycleResult(
            master_profile_id=result.profile.id,
            lifecycle_status=result.profile.lifecycle_status,
            availability_status=result.profile.availability_status,
        )

    def moderate_review(self, command: AdminModerateReviewCommand) -> AdminReviewModerationResult:
        result = self._reviews_service.moderate_review(
            ModerateReviewCommand(
                review_id=command.review_id,
                target_status=command.target_status,
                actor_type="admin",
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
            )
        )
        return AdminReviewModerationResult(
            review_id=result.review.id,
            moderation_status=result.version.moderation_status,
            approved_review_count=result.public_rating.approved_review_count,
            average_stars=result.public_rating.average_stars,
        )

    def apply_penalty(self, command: AdminApplyPenaltyCommand) -> AdminPenaltyApplyResult:
        applied_at = command.applied_at or self._clock.now()
        result = self._penalties_service.apply_penalty(
            ApplyPenaltyCommand(
                rule_code=command.rule_code,
                order_id=command.order_id,
                master_profile_id=command.master_profile_id,
                order_assignment_id=command.order_assignment_id,
                applied_at=applied_at,
                actor_type="admin",
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
            )
        )
        return AdminPenaltyApplyResult(
            penalty_event_id=result.penalty_event.id,
            rule_code=result.resolved_rule.rule_code,
        )

    def waive_penalty(self, command: AdminWaivePenaltyCommand) -> AdminPenaltyWaiverResult:
        waived_at = command.waived_at or self._clock.now()
        result = self._penalties_service.waive_penalty(
            WaivePenaltyCommand(
                penalty_event_id=command.penalty_event_id,
                waived_at=waived_at,
                reason=command.reason,
                actor_type="admin",
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
            )
        )
        return AdminPenaltyWaiverResult(
            penalty_event_id=result.penalty_event.id,
            waived_at=result.penalty_event.waived_at,
        )

    def force_cancel_order(self, command: AdminForceCancelOrderCommand) -> AdminOrderOverrideResult:
        canceled_at = command.canceled_at or self._clock.now()
        with self._uow_factory() as uow:
            assignment = self._dispatch_service.get_active_assignment(command.order_id, for_update=True, uow=uow)
            if assignment is not None:
                self._dispatch_service.revoke_assignment(
                    RevokeAssignmentCommand(
                        order_id=command.order_id,
                        assignment_id=assignment.id,
                        revoked_at=canceled_at,
                        reason="admin_force_canceled",
                        actor_type="admin",
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    ),
                    uow=uow,
                )
            order = self._orders_service.force_cancel_order(
                ForceCancelOrderCommand(
                    order_id=command.order_id,
                    canceled_at=canceled_at,
                    reason=command.reason,
                    actor_type="admin",
                    actor_ref=command.actor_ref,
                    event_payload=command.event_payload,
                ),
                uow=uow,
            )
            uow.commit()
            return AdminOrderOverrideResult(order_id=order.id, status=order.status)

    def force_reopen_order(self, command: AdminForceReopenOrderCommand) -> AdminOrderOverrideResult:
        reopened_at = command.reopened_at or self._clock.now()
        order = self._orders_service.force_reopen_order(
            ForceReopenOrderCommand(
                order_id=command.order_id,
                reopened_at=reopened_at,
                actor_type="admin",
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
            )
        )
        return AdminOrderOverrideResult(order_id=order.id, status=order.status)

    def reassign_order(self, command: AdminReassignOrderCommand) -> AdminReassignOrderResult:
        reassigned_at = command.reassigned_at or self._clock.now()
        with self._uow_factory() as uow:
            assignment = self._dispatch_service.get_active_assignment(command.order_id, for_update=True, uow=uow)
            if assignment is None:
                raise ValidationError(f"Order {command.order_id} does not have an active assignment to reassign.")
            self._dispatch_service.revoke_assignment(
                RevokeAssignmentCommand(
                    order_id=command.order_id,
                    assignment_id=assignment.id,
                    revoked_at=reassigned_at,
                    reason=command.reason,
                    actor_type="admin",
                    actor_ref=command.actor_ref,
                    event_payload=command.event_payload,
                ),
                uow=uow,
            )
            batch_result = self._dispatch_service.dispatch_next_batch(
                DispatchBatchCommand(
                    order_id=command.order_id,
                    batch_size=command.batch_size,
                    offered_at=reassigned_at,
                    actor_type="admin",
                    actor_ref=command.actor_ref,
                    event_payload=command.event_payload,
                ),
                uow=uow,
            )
            uow.commit()
            return AdminReassignOrderResult(
                order_id=command.order_id,
                revoked_assignment_id=assignment.id,
                batch_no=batch_result.batch_no,
            )

    def get_audit_timeline(self, query: AuditTimelineQuery):
        return self._audit_timeline_query.query_timeline(query)

    def list_master_cases(self, query: ListMasterCasesQuery):
        return self._admin_query.list_master_cases(query)

    def list_review_cases(self, query: ListReviewCasesQuery):
        return self._admin_query.list_review_cases(query)

    def list_penalty_cases(self, query: ListPenaltyCasesQuery):
        return self._admin_query.list_penalty_cases(query)

    def list_order_cases(self, query: ListOrderCasesQuery):
        return self._admin_query.list_order_cases(query)
