"""Pure public-rating aggregation rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
from uuid import UUID

from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


@dataclass(frozen=True, slots=True)
class RatingInputVersion:
    review_id: UUID
    version_no: int
    stars: int
    moderation_status: ReviewModerationStatus


@dataclass(frozen=True, slots=True)
class PublicRatingAggregate:
    approved_review_count: int
    average_stars: float


def latest_approved_versions(versions: Iterable[RatingInputVersion]) -> tuple[RatingInputVersion, ...]:
    latest_by_review: dict[UUID, RatingInputVersion] = {}
    for version in versions:
        if version.moderation_status is not ReviewModerationStatus.APPROVED:
            continue
        current = latest_by_review.get(version.review_id)
        if current is None or version.version_no > current.version_no:
            latest_by_review[version.review_id] = version
    return tuple(sorted(latest_by_review.values(), key=lambda item: (str(item.review_id), item.version_no)))


def build_public_rating_aggregate(versions: Iterable[RatingInputVersion]) -> PublicRatingAggregate:
    items = tuple(versions)
    if not items:
        return PublicRatingAggregate(approved_review_count=0, average_stars=0.0)
    average = round(sum(item.stars for item in items) / len(items), 2)
    return PublicRatingAggregate(approved_review_count=len(items), average_stars=average)