from __future__ import annotations

import pytest

from service_marketplace.modules.orders.application.dto import ForceCancelOrderCommand, ForceReopenOrderCommand
from service_marketplace.modules.orders.application.service import OrdersService
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.orders.domain.errors import InvalidAdminOrderOverrideError
from tests.support.assertions import assert_single_audit_event
from tests.support.builders import build_order_snapshot
from tests.support.fakes import FakeCatalogValidation, FakeOrderEventWriter, FakeOrderStore, FakeUnitOfWorkFactory, RecordingAuditPort, RecordingOutboundPort


def build_service(fake_clock, order):
    return OrdersService(
        order_store=FakeOrderStore((order,)),
        order_event_writer=FakeOrderEventWriter(),
        catalog_validation=FakeCatalogValidation(),
        audit_port=RecordingAuditPort(),
        outbound_event_port=RecordingOutboundPort(),
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )


def test_force_cancel_clears_assignment_and_deadlines(fake_clock):
    order = build_order_snapshot(
        status=OrderStatus.ASSIGNED,
        assigned_master_profile_id=__import__("uuid").uuid4(),
        next_master_action_due_at=fake_clock.now(),
        last_meaningful_master_action_at=fake_clock.now(),
    )
    service = build_service(fake_clock, order)

    canceled = service.force_cancel_order(
        ForceCancelOrderCommand(
            order_id=order.id,
            canceled_at=fake_clock.now(),
            reason="admin_override",
            actor_ref="admin-1",
        )
    )

    assert canceled.status is OrderStatus.CANCELED
    assert canceled.assigned_master_profile_id is None
    assert canceled.next_master_action_due_at is None
    event = assert_single_audit_event(service._audit_port, event_name="order_force_canceled")
    assert event["payload"]["reason"] == "admin_override"


def test_force_reopen_only_allows_canceled_or_expired(fake_clock):
    order = build_order_snapshot(status=OrderStatus.COMPLETED)
    service = build_service(fake_clock, order)

    with pytest.raises(InvalidAdminOrderOverrideError):
        service.force_reopen_order(
            ForceReopenOrderCommand(
                order_id=order.id,
                reopened_at=fake_clock.now(),
                actor_ref="admin-1",
            )
        )
