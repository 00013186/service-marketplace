"""Dispatch application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus
from service_marketplace.modules.orders.public import OrderSnapshot


@dataclass(frozen=True, slots=True)
class OrderOfferSnapshot:
    id: UUID
    order_id: UUID
    master_profile_id: UUID
    dispatch_batch_no: int
    status: OrderOfferStatus
    offered_at: datetime
    expires_at: datetime
    responded_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class OrderAssignmentSnapshot:
    id: UUID
    order_id: UUID
    master_profile_id: UUID
    status: OrderAssignmentStatus
    assigned_at: datetime
    closed_at: datetime | None = None
    revoked_reason: str | None = None


@dataclass(frozen=True, slots=True)
class DueOfferBatchSnapshot:
    order_id: UUID
    dispatch_batch_no: int
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class OfferCreation:
    order_id: UUID
    master_profile_id: UUID
    dispatch_batch_no: int
    offered_at: datetime
    expires_at: datetime
    status: OrderOfferStatus = OrderOfferStatus.PENDING


@dataclass(frozen=True, slots=True)
class AssignmentCreation:
    order_id: UUID
    master_profile_id: UUID
    assigned_at: datetime
    status: OrderAssignmentStatus = OrderAssignmentStatus.ACTIVE


@dataclass(frozen=True, slots=True)
class DispatchBatchCommand:
    order_id: UUID
    batch_size: int = 10
    offered_at: datetime | None = None
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class DispatchBatchResult:
    order_id: UUID
    batch_no: int
    selected_candidates: tuple[DispatchCandidate, ...]
    offers: tuple[OrderOfferSnapshot, ...]


@dataclass(frozen=True, slots=True)
class AcceptOfferCommand:
    order_id: UUID
    offer_id: UUID
    master_profile_id: UUID
    accepted_at: datetime
    actor_type: str = "master"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AcceptOfferResult:
    order: OrderSnapshot
    accepted_offer: OrderOfferSnapshot
    assignment: OrderAssignmentSnapshot


@dataclass(frozen=True, slots=True)
class RevokeAssignmentCommand:
    order_id: UUID
    assignment_id: UUID
    revoked_at: datetime
    reason: str
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class RevokeAssignmentResult:
    order: OrderSnapshot
    assignment: OrderAssignmentSnapshot


@dataclass(frozen=True, slots=True)
class ProcessDueOfferExpiriesCommand:
    processed_at: datetime | None = None
    limit: int = 50
    batch_size: int = 10
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ProcessDueOfferExpiriesResult:
    processed_batches: int
    skipped_batches: int
    expired_order_ids: tuple[UUID, ...] = ()
    redispatched_order_ids: tuple[UUID, ...] = ()


@dataclass(frozen=True, slots=True)
class OutboundDispatchEvent:
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    aggregate_id: UUID
    payload: Mapping[str, Any] = field(default_factory=dict)
