from __future__ import annotations

from dataclasses import replace

import pytest
import sqlalchemy as sa

from service_marketplace.modules.orders.application.dto import OrderEventRecord
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.orders.persistence.order_event_store import SqlAlchemyOrderEventStore
from service_marketplace.modules.orders.persistence.order_store import SqlAlchemyOrderStore
from tests.support.builders import build_order_snapshot


@pytest.mark.integration
def test_orders_store_and_event_writer_round_trip(session_factory, uow_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    store = SqlAlchemyOrderStore(session_factory)
    event_store = SqlAlchemyOrderEventStore()
    order = build_order_snapshot(
        client_profile_id=refs["client_profile_id"],
        service_category_id=refs["service_category_id"],
        service_area_id=refs["service_area_id"],
        created_at=utc_now,
        updated_at=utc_now,
    )

    with uow_factory() as uow:
        store.add(uow, order)
        event_store.append(
            uow,
            OrderEventRecord(
                order_id=order.id,
                event_type="order_submitted",
                actor_type="client",
                actor_ref="integration-client",
                payload={"source": "integration"},
                occurred_at=utc_now,
            ),
        )
        uow.commit()

    fetched = store.get(None, order.id)
    assert fetched is not None
    assert fetched.status is OrderStatus.SUBMITTED
    assert fetched.description == order.description

    updated = replace(order, status=OrderStatus.OPEN_FOR_OFFERS, updated_at=utc_now)
    with uow_factory() as uow:
        store.save(uow, updated)
        uow.commit()

    assert store.get(None, order.id).status is OrderStatus.OPEN_FOR_OFFERS
    with session_factory() as session:
        event_types = session.execute(
            sa.select(tables["order_events"].c.event_type).where(tables["order_events"].c.order_id == order.id)
        ).scalars().all()
    assert event_types == ["order_submitted"]
