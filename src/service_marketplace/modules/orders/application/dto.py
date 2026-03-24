"""Orders application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.orders.domain.enums import OrderStatus


@dataclass(frozen=True, slots=True)
class OrderSnapshot:
    id: UUID
    client_profile_id: UUID
    service_category_id: UUID
    service_area_id: UUID
    status: OrderStatus
    description: str
    assigned_master_profile_id: UUID | None = None
    budget_note: str | None = None
    address_text: str | None = None
    last_meaningful_master_action_at: datetime | None = None
    next_master_action_due_at: datetime | None = None
    completed_at: datetime | None = None
    canceled_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class OrderEventRecord:
    order_id: UUID
    event_type: str
    actor_type: str | None
    actor_ref: str | None = None
    payload: Mapping[str, Any] | None = None
    occurred_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class CreateOrderCommand:
    client_profile_id: UUID
    service_category_id: UUID
    service_area_id: UUID
    description: str
    budget_note: str | None = None
    address_text: str | None = None
    actor_type: str = "client"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class OpenOrderForOffersCommand:
    order_id: UUID
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AssignMasterCommand:
    order_id: UUID
    master_profile_id: UUID
    assigned_at: datetime
    next_master_action_due_at: datetime
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class RecordMasterActivityCommand:
    order_id: UUID
    master_profile_id: UUID
    activity_type: str
    acted_at: datetime
    next_master_action_due_at: datetime
    actor_type: str = "master"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class StartInProgressCommand:
    order_id: UUID
    master_profile_id: UUID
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
class CompleteOrderCommand:
    order_id: UUID
    completed_at: datetime
    actor_type: str = "client"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ExpireOrderCommand:
    order_id: UUID
    expired_at: datetime
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ReopenAfterRevocationCommand:
    order_id: UUID
    reopened_at: datetime
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class CancelOrderCommand:
    order_id: UUID
    canceled_at: datetime
    reason: str
    actor_type: str
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ForceCancelOrderCommand:
    order_id: UUID
    canceled_at: datetime
    reason: str
    actor_type: str = "admin"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ForceReopenOrderCommand:
    order_id: UUID
    reopened_at: datetime
    actor_type: str = "admin"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class OutboundOrderEvent:
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    order_id: UUID
    payload: Mapping[str, Any] = field(default_factory=dict)
