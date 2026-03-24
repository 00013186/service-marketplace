"""Audit timeline query DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuditTimelineEntry:
    id: UUID
    event_name: str
    aggregate_type: str
    aggregate_id: UUID
    actor_type: str | None
    actor_ref: str | None
    payload: Mapping[str, Any] | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class AuditTimelineQuery:
    aggregate_type: str | None = None
    aggregate_id: UUID | None = None
    actor_type: str | None = None
    actor_ref: str | None = None
    occurred_after: datetime | None = None
    occurred_before: datetime | None = None
    limit: int = 100


@dataclass(frozen=True, slots=True)
class AuditTimelineResult:
    entries: tuple[AuditTimelineEntry, ...]
