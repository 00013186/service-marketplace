from __future__ import annotations

from datetime import timedelta

from service_marketplace.modules.dispatch.application.dto import ProcessDueOfferExpiriesCommand
from service_marketplace.modules.dispatch.application.service import DispatchService
from service_marketplace.modules.orders.domain.enums import OrderStatus
from tests.support.builders import build_dispatch_candidate, build_offer_snapshot, build_order_snapshot
from tests.support.fakes import FakeAssignmentStore, FakeCandidateReader, FakeOfferStore, FakeUnitOfWorkFactory, FixedAssignmentDeadlinePort, FixedOfferExpiryPolicyPort, RecordingAuditPort, RecordingOrdersPublicService, RecordingOutboundPort


def build_service(fake_clock, order, offers, candidates=()):
    return DispatchService(
        orders_service=RecordingOrdersPublicService((order,)),
        candidate_reader=FakeCandidateReader(tuple(candidates)),
        offer_store=FakeOfferStore(tuple(offers)),
        assignment_store=FakeAssignmentStore(),
        assignment_deadline_port=FixedAssignmentDeadlinePort(fake_clock.now() + timedelta(hours=1)),
        offer_expiry_policy_port=FixedOfferExpiryPolicyPort(fake_clock.now() + timedelta(minutes=5)),
        audit_port=RecordingAuditPort(),
        outbound_event_port=RecordingOutboundPort(),
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )


def test_process_due_offer_expiries_expires_order_when_no_eligible_masters(fake_clock):
    order = build_order_snapshot(status=OrderStatus.OPEN_FOR_OFFERS)
    offer = build_offer_snapshot(order_id=order.id, expires_at=fake_clock.now())
    service = build_service(fake_clock, order, (offer,))

    result = service.process_due_offer_expiries(ProcessDueOfferExpiriesCommand(processed_at=fake_clock.now()))

    assert result.processed_batches == 1
    assert result.expired_order_ids == (order.id,)
    assert service._orders_service.orders[order.id].status is OrderStatus.EXPIRED


def test_process_due_offer_expiries_skips_non_open_orders(fake_clock):
    order = build_order_snapshot(status=OrderStatus.ASSIGNED)
    offer = build_offer_snapshot(order_id=order.id, expires_at=fake_clock.now())
    service = build_service(fake_clock, order, (offer,), candidates=(build_dispatch_candidate(service_category_id=order.service_category_id, service_area_id=order.service_area_id),))

    result = service.process_due_offer_expiries(ProcessDueOfferExpiriesCommand(processed_at=fake_clock.now()))

    assert result.processed_batches == 1
    assert result.skipped_batches == 1
    assert result.expired_order_ids == ()
