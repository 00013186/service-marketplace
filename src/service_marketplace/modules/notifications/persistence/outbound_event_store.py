"""Concrete outbound-event persistence adapter."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

import sqlalchemy as sa

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.notifications.application.dto import OutboundEventSnapshot
from service_marketplace.modules.notifications.domain.enums import OutboundEventStatus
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

    def claim_due_batch(
        self,
        uow: UnitOfWork,
        *,
        available_before: datetime,
        batch_size: int,
        lease_seconds: int,
    ) -> tuple[OutboundEventSnapshot, ...]:
        session = require_session(uow)
        lease_until = available_before + timedelta(seconds=max(lease_seconds, 1))
        stmt = (
            sa.select(OutboundEvent)
            .where(
                sa.or_(
                    sa.and_(
                        OutboundEvent.status == OutboundEventStatus.PENDING,
                        OutboundEvent.available_at <= available_before,
                    ),
                    sa.and_(
                        OutboundEvent.status == OutboundEventStatus.PROCESSING,
                        OutboundEvent.available_at <= available_before,
                    ),
                )
            )
            .order_by(OutboundEvent.available_at.asc(), OutboundEvent.created_at.asc(), OutboundEvent.id.asc())
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        entities = session.execute(stmt).scalars().all()
        for entity in entities:
            entity.status = OutboundEventStatus.PROCESSING
            entity.available_at = lease_until
            entity.attempt_count = int(entity.attempt_count) + 1
        session.flush()
        return tuple(_to_snapshot(entity) for entity in entities)

    def mark_sent(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        sent_at: datetime,
        attempt_count: int,
    ) -> bool:
        session = require_session(uow)
        entity = session.get(OutboundEvent, event_id)
        if entity is None or entity.status in (OutboundEventStatus.SENT, OutboundEventStatus.FAILED):
            return False
        entity.status = OutboundEventStatus.SENT
        entity.sent_at = sent_at
        entity.available_at = sent_at
        entity.last_error = None
        entity.attempt_count = max(int(entity.attempt_count), attempt_count)
        session.flush()
        return True

    def schedule_retry(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        available_at: datetime,
        error_text: str,
        attempt_count: int,
    ) -> bool:
        session = require_session(uow)
        entity = session.get(OutboundEvent, event_id)
        if entity is None or entity.status in (OutboundEventStatus.SENT, OutboundEventStatus.FAILED):
            return False
        entity.status = OutboundEventStatus.PENDING
        entity.available_at = available_at
        entity.last_error = error_text
        entity.attempt_count = max(int(entity.attempt_count), attempt_count)
        session.flush()
        return True

    def mark_failed(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        error_text: str,
        attempt_count: int,
    ) -> bool:
        session = require_session(uow)
        entity = session.get(OutboundEvent, event_id)
        if entity is None or entity.status in (OutboundEventStatus.SENT, OutboundEventStatus.FAILED):
            return False
        entity.status = OutboundEventStatus.FAILED
        entity.last_error = error_text
        entity.attempt_count = max(int(entity.attempt_count), attempt_count)
        session.flush()
        return True


def _resolve_aggregate_id(event: object) -> str | None:
    aggregate_id = getattr(event, "aggregate_id", None)
    if aggregate_id is None:
        aggregate_id = getattr(event, "order_id", None)
    return None if aggregate_id is None else str(aggregate_id)


def _to_snapshot(entity: OutboundEvent) -> OutboundEventSnapshot:
    return OutboundEventSnapshot(
        id=entity.id,
        aggregate_type=entity.aggregate_type,
        aggregate_id=entity.aggregate_id,
        event_type=entity.event_type,
        channel=entity.channel,
        recipient_ref=entity.recipient_ref,
        payload=dict(entity.payload_json),
        status=entity.status,
        attempt_count=entity.attempt_count,
        available_at=entity.available_at,
        sent_at=entity.sent_at,
        last_error=entity.last_error,
    )
