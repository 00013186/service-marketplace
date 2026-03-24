"""Read-only audit timeline query adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.modules.audit.queries.dto import AuditTimelineEntry, AuditTimelineQuery, AuditTimelineResult
from service_marketplace.modules.audit.persistence.models import AuditEvent


class SqlAlchemyAuditTimelineQuery:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def query_timeline(self, query: AuditTimelineQuery) -> AuditTimelineResult:
        stmt = sa.select(AuditEvent)
        if query.aggregate_type is not None:
            stmt = stmt.where(AuditEvent.aggregate_type == query.aggregate_type)
        if query.aggregate_id is not None:
            stmt = stmt.where(AuditEvent.aggregate_id == query.aggregate_id)
        if query.actor_type is not None:
            stmt = stmt.where(AuditEvent.actor_type == query.actor_type)
        if query.actor_ref is not None:
            stmt = stmt.where(AuditEvent.actor_ref == query.actor_ref)
        if query.occurred_after is not None:
            stmt = stmt.where(AuditEvent.created_at >= query.occurred_after)
        if query.occurred_before is not None:
            stmt = stmt.where(AuditEvent.created_at <= query.occurred_before)
        stmt = stmt.order_by(AuditEvent.created_at.desc()).limit(query.limit)
        with self._session_factory() as session:
            entities = session.execute(stmt).scalars().all()
        return AuditTimelineResult(entries=tuple(_to_entry(entity) for entity in entities))


def _to_entry(entity: AuditEvent) -> AuditTimelineEntry:
    return AuditTimelineEntry(
        id=entity.id,
        event_name=entity.event_name,
        aggregate_type=entity.aggregate_type,
        aggregate_id=entity.aggregate_id,
        actor_type=entity.actor_type,
        actor_ref=entity.actor_ref,
        payload=entity.payload_json,
        created_at=entity.created_at,
    )
