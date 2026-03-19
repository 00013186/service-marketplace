"""Fulfillment application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.fulfillment.domain.enums import MeaningfulMasterAction
from service_marketplace.modules.orders.public import OrderSnapshot


@dataclass(frozen=True, slots=True)
class RecordMasterActionCommand:
    order_id: UUID
    master_profile_id: UUID
    action: MeaningfulMasterAction
    acted_at: datetime
    next_master_action_due_at: datetime
    actor_type: str = "master"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class RequestClientConfirmationCommand:
    order_id: UUID
    master_profile_id: UUID
    acted_at: datetime
    next_master_action_due_at: datetime
    actor_type: str = "master"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class FulfillmentActionResult:
    order: OrderSnapshot
    action: MeaningfulMasterAction
    status_changed: bool


@dataclass(frozen=True, slots=True)
class OutboundFulfillmentEvent:
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    aggregate_id: UUID
    payload: Mapping[str, Any] = field(default_factory=dict)