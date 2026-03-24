"""Notifications application DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.notifications.domain.enums import OutboundEventStatus


@dataclass(frozen=True, slots=True)
class OutboundEventSnapshot:
    id: UUID
    aggregate_type: str
    aggregate_id: str | None
    event_type: str
    channel: str
    recipient_ref: str
    payload: Mapping[str, Any]
    status: OutboundEventStatus
    attempt_count: int
    available_at: datetime
    sent_at: datetime | None = None
    last_error: str | None = None


@dataclass(frozen=True, slots=True)
class NotificationDeliveryInstruction:
    outbound_event_id: UUID
    channel: str
    chat_id: int
    text: str
    parse_mode: str | None = None


@dataclass(frozen=True, slots=True)
class ProcessOutboundEventsCommand:
    available_before: datetime | None = None
    batch_size: int = 50


@dataclass(frozen=True, slots=True)
class ProcessOutboundEventsResult:
    claimed_count: int
    sent_count: int
    retried_count: int
    failed_count: int
