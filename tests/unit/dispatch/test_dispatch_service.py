from __future__ import annotations

from datetime import timedelta

from service_marketplace.modules.dispatch.application.dto import AcceptOfferCommand, RevokeAssignmentCommand
from service_marketplace.modules.dispatch.application.service import DispatchService
from service_marketplace.modules.dispatch.domain.enums import OrderOfferStatus
from service_marketplace.modules.orders.domain.enums import OrderStatus
from tests.support.assertions import assert_single_audit_event
from tests.support.builders import build_assignment_snapshot, build_dispatch_candidate, build_offer_snapshot, build_order_snapshot
from tests.support.fakes import FakeAssignmentStore, FakeCandidateReader, FakeOfferStore, FakeUnitOfWorkFactory, FixedAssignmentDeadlinePort, FixedOfferExpiryPolicyPort, RecordingAuditPort, RecordingOrdersPublicService, RecordingOutboundPort


def build_service(fake_clock, order, offers=(), assignments=(), candidates=()):
    audit = RecordingAuditPort()
    service = DispatchService(
        orders_service=RecordingOrdersPublicService((order,)),
        candidate_reader=FakeCandidateReader(tuple(candidates)),
        offer_store=FakeOfferStore(tuple(offers)),
        assignment_store=FakeAssignmentStore(tuple(assignments)),
        assignment_deadline_port=FixedAssignmentDeadlinePort(fake_clock.now() + timedelta(hours=1)),
        offer_expiry_policy_port=FixedOfferExpiryPolicyPort(fake_clock.now() + timedelta(minutes=10)),
        audit_port=audit,
        outbound_event_port=RecordingOutboundPort(),
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )
    return service, audit


def test_accept_offer_assigns_master_and_closes_other_offers(fake_clock):
    order = build_order_snapshot(status=OrderStatus.OPEN_FOR_OFFERS)
    winning_offer = build_offer_snapshot(order_id=order.id, master_profile_id=__import__("uuid").uuid4())
    losing_offer = build_offer_snapshot(order_id=order.id, master_profile_id=__import__("uuid").uuid4())
    candidates = (
        build_dispatch_candidate(master_profile_id=winning_offer.master_profile_id, service_category_id=order.service_category_id, service_area_id=order.service_area_id),
        build_dispatch_candidate(master_profile_id=losing_offer.master_profile_id, service_category_id=order.service_category_id, service_area_id=order.service_area_id),
    )
    service, audit = build_service(fake_clock, order, offers=(winning_offer, losing_offer), candidates=candidates)

    result = service.accept_offer(
        AcceptOfferCommand(
            order_id=order.id,
            offer_id=winning_offer.id,
            master_profile_id=winning_offer.master_profile_id,
            accepted_at=fake_clock.now(),
        )
    )

    assert result.order.status is OrderStatus.ASSIGNED
    assert result.accepted_offer.status is OrderOfferStatus.ACCEPTED
    other_offer = service._offer_store.offers[losing_offer.id]
    assert other_offer.status is OrderOfferStatus.CLOSED
    assert service._assignment_deadline_port.call_count == 1
    assert_single_audit_event(audit, event_name="offer_accepted")


def test_revoke_assignment_reopens_order(fake_clock):
    order = build_order_snapshot(status=OrderStatus.ASSIGNED, assigned_master_profile_id=__import__("uuid").uuid4())
    assignment = build_assignment_snapshot(order_id=order.id, master_profile_id=order.assigned_master_profile_id)
    service, audit = build_service(fake_clock, order, assignments=(assignment,))

    result = service.revoke_assignment(
        RevokeAssignmentCommand(
            order_id=order.id,
            assignment_id=assignment.id,
            revoked_at=fake_clock.now(),
            reason="admin_reassign",
        )
    )

    assert result.assignment.status.value == "revoked"
    assert result.order.status is OrderStatus.OPEN_FOR_OFFERS
    event = assert_single_audit_event(audit, event_name="assignment_revoked")
    assert event["payload"]["reason"] == "admin_reassign"
