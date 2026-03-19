"""Concrete audit-event writer."""

from __future__ import annotations

from typing import Any, Mapping
from uuid import UUID

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.audit.persistence.models import AuditEvent


class SqlAlchemyAuditEventStore:
    def write(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_type: str,
        aggregate_id: UUID,
        actor_type: str | None,
        actor_ref: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> None:
        session = require_session(uow)
        session.add(
            AuditEvent(
                event_name=event_name,
                aggregate_type=aggregate_type,
                aggregate_id=aggregate_id,
                actor_type=actor_type,
                actor_ref=actor_ref,
                payload_json=dict(payload) if payload is not None else None,
            )
        )