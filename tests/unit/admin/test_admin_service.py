from __future__ import annotations

from uuid import uuid4

from service_marketplace.modules.admin.application.dto import AdminForceCancelOrderCommand, AdminReassignOrderCommand
from service_marketplace.modules.admin.application.service import AdminService
from service_marketplace.modules.audit.queries.dto import AuditTimelineResult
from service_marketplace.modules.masters.application.dto import MasterLifecycleMutationResult
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.application.dto import PublicRatingAggregateResult, ReviewModerationResult
from tests.support.builders import build_assignment_snapshot, build_master_profile_snapshot, build_order_snapshot, build_review_history_snapshot, build_review_snapshot
from tests.support.fakes import FakeAdminQuery, FakeAuditTimelineQuery, FakeUnitOfWorkFactory, RecordingDispatchPublicService, RecordingOrdersPublicService, RecordingPenaltiesPublicService, RecordingReviewsPublicService


class OrderedOrdersService(RecordingOrdersPublicService):
    def __init__(self, call_order, orders=()):
        super().__init__(tuple(orders))
        self._call_order = call_order
        self.received_uows = []

    def force_cancel_order(self, command, *, uow=None):
        self._call_order.append("force_cancel")
        self.received_uows.append(uow)
        return super().force_cancel_order(command, uow=uow)


class OrderedDispatchService(RecordingDispatchPublicService):
    def __init__(self, call_order, *, active_assignment=None, order=None):
        super().__init__(active_assignment=active_assignment, order=order)
        self._call_order = call_order
        self.received_uows = []

    def revoke_assignment(self, command, *, uow=None):
        self._call_order.append("revoke")
        self.received_uows.append(uow)
        return super().revoke_assignment(command, uow=uow)

    def dispatch_next_batch(self, command, *, uow=None):
        self._call_order.append("dispatch")
        self.received_uows.append(uow)
        return super().dispatch_next_batch(command, uow=uow)


def build_service(fake_clock, *, order, assignment):
    call_order = []
    uow_factory = FakeUnitOfWorkFactory()
    orders_service = OrderedOrdersService(call_order, orders=(order,))
    dispatch_service = OrderedDispatchService(call_order, active_assignment=assignment, order=order)
    master_profile = build_master_profile_snapshot()
    review = build_review_snapshot()
    review_version = build_review_history_snapshot(review_id=review.id)
    review_result = ReviewModerationResult(
        review=review,
        version=review_version,
        public_rating=PublicRatingAggregateResult(
            master_profile_id=review.master_profile_id,
            approved_review_count=1,
            average_stars=5.0,
        ),
    )
    service = AdminService(
        masters_service=type("MastersStub", (), {"set_lifecycle_status": lambda self, command, uow=None: MasterLifecycleMutationResult(profile=master_profile)})(),
        reviews_service=RecordingReviewsPublicService(review_result),
        penalties_service=RecordingPenaltiesPublicService(),
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        audit_timeline_query=FakeAuditTimelineQuery(AuditTimelineResult(entries=())),
        admin_query=FakeAdminQuery(),
        uow_factory=uow_factory,
        clock=fake_clock,
    )
    return service, call_order, uow_factory, orders_service, dispatch_service


def test_force_cancel_order_revokes_then_calls_orders_override(fake_clock):
    order = build_order_snapshot(status=OrderStatus.ASSIGNED, assigned_master_profile_id=uuid4())
    assignment = build_assignment_snapshot(order_id=order.id, master_profile_id=order.assigned_master_profile_id)
    service, call_order, uow_factory, orders_service, dispatch_service = build_service(fake_clock, order=order, assignment=assignment)

    result = service.force_cancel_order(
        AdminForceCancelOrderCommand(
            order_id=order.id,
            reason="manual_override",
            actor_ref="admin-1",
            canceled_at=fake_clock.now(),
        )
    )

    assert result.order_id == order.id
    assert result.status.value == "canceled"
    assert call_order == ["revoke", "force_cancel"]
    assert dispatch_service.revoke_calls[0].reason == "admin_force_canceled"
    assert orders_service.force_cancel_calls[0].reason == "manual_override"
    assert dispatch_service.received_uows[0] is orders_service.received_uows[0]
    assert uow_factory.instances[-1].commit_count == 1


def test_reassign_order_revokes_then_dispatches_next_batch(fake_clock):
    order = build_order_snapshot(status=OrderStatus.ASSIGNED, assigned_master_profile_id=uuid4())
    assignment = build_assignment_snapshot(order_id=order.id, master_profile_id=order.assigned_master_profile_id)
    service, call_order, uow_factory, _orders_service, dispatch_service = build_service(fake_clock, order=order, assignment=assignment)

    result = service.reassign_order(
        AdminReassignOrderCommand(
            order_id=order.id,
            actor_ref="admin-1",
            reason="manual_reassign",
            reassigned_at=fake_clock.now(),
        )
    )

    assert result.order_id == order.id
    assert result.revoked_assignment_id == assignment.id
    assert result.batch_no == 1
    assert call_order == ["revoke", "dispatch"]
    assert dispatch_service.revoke_calls[0].reason == "manual_reassign"
    assert dispatch_service.dispatch_next_batch_calls[0].reason == "manual_reassign"
    assert dispatch_service.received_uows[0] is dispatch_service.received_uows[1]
    assert uow_factory.instances[-1].commit_count == 1
