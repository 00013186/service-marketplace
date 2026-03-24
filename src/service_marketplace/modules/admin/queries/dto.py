"""Admin operational query DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


@dataclass(frozen=True, slots=True)
class ListMasterCasesQuery:
    limit: int = 50


@dataclass(frozen=True, slots=True)
class ListReviewCasesQuery:
    limit: int = 50


@dataclass(frozen=True, slots=True)
class ListPenaltyCasesQuery:
    limit: int = 50


@dataclass(frozen=True, slots=True)
class ListOrderCasesQuery:
    limit: int = 50


@dataclass(frozen=True, slots=True)
class MasterAdminCase:
    master_profile_id: UUID
    public_display_name: str | None
    lifecycle_status: MasterLifecycleStatus
    availability_status: MasterAvailabilityStatus
    reliability_score_current: int
    updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class ReviewModerationCase:
    review_id: UUID
    order_id: UUID
    master_profile_id: UUID
    latest_version_no: int
    moderation_status: ReviewModerationStatus
    stars: int
    comment_text: str | None
    created_at: datetime | None


@dataclass(frozen=True, slots=True)
class PenaltyAdminCase:
    penalty_event_id: UUID
    order_id: UUID
    master_profile_id: UUID
    rule_code: str
    created_at: datetime | None
    waived_at: datetime | None
    waive_reason: str | None


@dataclass(frozen=True, slots=True)
class OrderOperationalCase:
    order_id: UUID
    client_profile_id: UUID
    assigned_master_profile_id: UUID | None
    status: OrderStatus
    next_master_action_due_at: datetime | None
    updated_at: datetime | None
