"""Reviews application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


@dataclass(frozen=True, slots=True)
class ReviewSnapshot:
    id: UUID
    order_id: UUID
    client_profile_id: UUID
    master_profile_id: UUID
    latest_version_no: int
    edit_window_ends_at: datetime | None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ReviewHistorySnapshot:
    id: UUID
    review_id: UUID
    version_no: int
    stars: int
    comment_text: str | None
    moderation_status: ReviewModerationStatus
    created_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class PublicRatingAggregateResult:
    master_profile_id: UUID
    approved_review_count: int
    average_stars: float


@dataclass(frozen=True, slots=True)
class SubmitReviewCommand:
    order_id: UUID
    client_profile_id: UUID
    stars: int
    comment_text: str | None
    submitted_at: datetime
    actor_type: str = "client"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class EditReviewCommand:
    review_id: UUID
    client_profile_id: UUID
    stars: int
    comment_text: str | None
    edited_at: datetime
    actor_type: str = "client"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ModerateReviewCommand:
    review_id: UUID
    target_status: ReviewModerationStatus
    actor_type: str = "admin"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class RebuildPublicRatingCommand:
    master_profile_id: UUID
    occurred_at: datetime | None = None
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ReviewMutationResult:
    review: ReviewSnapshot
    version: ReviewHistorySnapshot
    public_rating: PublicRatingAggregateResult


@dataclass(frozen=True, slots=True)
class ReviewModerationResult:
    review: ReviewSnapshot
    version: ReviewHistorySnapshot
    public_rating: PublicRatingAggregateResult


@dataclass(frozen=True, slots=True)
class RebuildPublicRatingResult:
    public_rating: PublicRatingAggregateResult
    recalculated_at: datetime


@dataclass(frozen=True, slots=True)
class OutboundReviewEvent:
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    aggregate_id: UUID
    payload: Mapping[str, Any] = field(default_factory=dict)
