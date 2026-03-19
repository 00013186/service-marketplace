"""Concrete order-event writer."""

from __future__ import annotations

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.orders.application.dto import OrderEventRecord
from service_marketplace.modules.orders.persistence.models import OrderEvent


class SqlAlchemyOrderEventStore:
    def append(self, uow: UnitOfWork, event: OrderEventRecord) -> None:
        session = require_session(uow)
        payload = None if event.payload is None else dict(event.payload)
        entity = OrderEvent(
            order_id=event.order_id,
            event_type=event.event_type,
            actor_type=event.actor_type,
            actor_ref=event.actor_ref,
            payload_json=payload,
        )
        if event.occurred_at is not None:
            entity.created_at = event.occurred_at
        session.add(entity)