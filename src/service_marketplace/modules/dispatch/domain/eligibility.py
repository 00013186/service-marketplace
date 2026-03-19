"""Dispatch eligibility rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class DispatchContext:
    order_id: UUID
    service_category_id: UUID
    service_area_id: UUID


@dataclass(frozen=True, slots=True)
class DispatchCandidate:
    master_profile_id: UUID
    service_category_id: UUID
    service_area_id: UUID
    lifecycle_status: str
    availability_status: str
    reliability_score: int
    has_active_order: bool
    fairness_cursor: datetime | None = None
    previously_offered: bool = False


def is_candidate_eligible(context: DispatchContext, candidate: DispatchCandidate) -> bool:
    return all(
        (
            candidate.service_category_id == context.service_category_id,
            candidate.service_area_id == context.service_area_id,
            candidate.lifecycle_status == "active",
            candidate.availability_status == "available",
            not candidate.has_active_order,
            not candidate.previously_offered,
        )
    )


def filter_eligible_candidates(
    context: DispatchContext,
    candidates: list[DispatchCandidate] | tuple[DispatchCandidate, ...],
) -> tuple[DispatchCandidate, ...]:
    return tuple(candidate for candidate in candidates if is_candidate_eligible(context, candidate))
