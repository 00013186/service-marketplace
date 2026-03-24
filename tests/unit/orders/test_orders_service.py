from __future__ import annotations

from service_marketplace.modules.orders.application.dto import CancelOrderCommand, CreateOrderCommand, OpenOrderForOffersCommand
from service_marketplace.modules.orders.application.service import OrdersService
from service_marketplace.modules.orders.domain.enums import OrderStatus
from tests.support.assertions import assert_single_audit_event
from tests.support.fakes import FakeCatalogValidation, FakeOrderEventWriter, FakeOrderStore, FakeUnitOfWorkFactory, RecordingAuditPort, RecordingOutboundPort


def build_service(fake_clock):
    category_id = __import__("uuid").uuid4()
    area_id = __import__("uuid").uuid4()
    service = OrdersService(
        order_store=FakeOrderStore(),
        order_event_writer=FakeOrderEventWriter(),
        catalog_validation=FakeCatalogValidation(category_ids={category_id}, service_area_ids={area_id}),
        audit_port=RecordingAuditPort(),
        outbound_event_port=RecordingOutboundPort(),
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )
    return service, category_id, area_id


def test_create_order_persists_and_audits(fake_clock):
    service, category_id, area_id = build_service(fake_clock)

    order = service.create_order(
        CreateOrderCommand(
            client_profile_id=__import__("uuid").uuid4(),
            service_category_id=category_id,
            service_area_id=area_id,
            description="  Fix sink  ",
            actor_ref="client-1",
        )
    )

    assert order.status is OrderStatus.SUBMITTED
    assert order.description == "Fix sink"
    assert service._order_store.get(None, order.id) == order
    assert service._order_event_writer.events[0].event_type == "order_submitted"
    event = assert_single_audit_event(service._audit_port, event_name="order_submitted")
    assert event["aggregate_id"] == order.id


def test_cancel_order_keeps_reason_in_audit_payload(fake_clock):
    service, category_id, area_id = build_service(fake_clock)
    order = service.create_order(
        CreateOrderCommand(
            client_profile_id=__import__("uuid").uuid4(),
            service_category_id=category_id,
            service_area_id=area_id,
            description="Task",
        )
    )
    service.open_for_offers(OpenOrderForOffersCommand(order_id=order.id))
    service._audit_port.events.clear()

    canceled = service.cancel_order(
        CancelOrderCommand(
            order_id=order.id,
            canceled_at=fake_clock.now(),
            reason="client_cancel",
            actor_type="client",
            actor_ref="client-1",
        )
    )

    assert canceled.status is OrderStatus.CANCELED
    event = assert_single_audit_event(service._audit_port, event_name="order_canceled")
    assert event["payload"]["reason"] == "client_cancel"
