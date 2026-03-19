"""Concrete outbound-event persistence adapter."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.notifications.persistence.models import OutboundEvent


class OutboundEventLike(Protocol):
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    payload: Mapping[str, Any]


class SqlAlchemyOutboundEventStore:
    def enqueue(self, uow: UnitOfWork, event: OutboundEventLike) -> None:
        session = require_session(uow)
        session.add(
            OutboundEvent(
                aggregate_type=event.aggregate_type,
                aggregate_id=_resolve_aggregate_id(event),
                event_type=event.event_type,
                channel=event.channel,
                recipient_ref=event.recipient_ref,
                payload_json=dict(event.payload),
            )
        )


def _resolve_aggregate_id(event: object) -> str | None:
    aggregate_id = getattr(event, "aggregate_id", None)
    if aggregate_id is None:
        aggregate_id = getattr(event, "order_id", None)
    return None if aggregate_id is None else str(aggregate_id)