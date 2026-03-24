"""Admin orchestration DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


@dataclass(frozen=True, slots=True)
class AdminSetMasterLifecycleCommand:
    master_profile_id: UUID
    target_status: MasterLifecycleStatus
    actor_ref: str
    reason: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminModerateReviewCommand:
    review_id: UUID
    target_status: ReviewModerationStatus
    actor_ref: str
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminApplyPenaltyCommand:
    rule_code: str
    order_id: UUID
    master_profile_id: UUID
    order_assignment_id: UUID | None
    actor_ref: str
    applied_at: datetime | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminWaivePenaltyCommand:
    penalty_event_id: UUID
    reason: str
    actor_ref: str
    waived_at: datetime | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminForceCancelOrderCommand:
    order_id: UUID
    reason: str
    actor_ref: str
    canceled_at: datetime | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminForceReopenOrderCommand:
    order_id: UUID
    actor_ref: str
    reopened_at: datetime | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminReassignOrderCommand:
    order_id: UUID
    actor_ref: str
    reason: str = "admin_reassign"
    batch_size: int = 10
    reassigned_at: datetime | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class AdminMasterLifecycleResult:
    master_profile_id: UUID
    lifecycle_status: MasterLifecycleStatus
    availability_status: MasterAvailabilityStatus


@dataclass(frozen=True, slots=True)
class AdminReviewModerationResult:
    review_id: UUID
    moderation_status: ReviewModerationStatus
    approved_review_count: int
    average_stars: float


@dataclass(frozen=True, slots=True)
class AdminPenaltyApplyResult:
    penalty_event_id: UUID
    rule_code: str


@dataclass(frozen=True, slots=True)
class AdminPenaltyWaiverResult:
    penalty_event_id: UUID
    waived_at: datetime | None


@dataclass(frozen=True, slots=True)
class AdminOrderOverrideResult:
    order_id: UUID
    status: OrderStatus


@dataclass(frozen=True, slots=True)
class AdminReassignOrderResult:
    order_id: UUID
    revoked_assignment_id: UUID
    batch_no: int
