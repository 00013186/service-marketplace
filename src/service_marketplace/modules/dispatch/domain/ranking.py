"""Dispatch ranking rules."""

from __future__ import annotations

from datetime import datetime, timezone

from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate


_MIN_CURSOR = datetime.min.replace(tzinfo=timezone.utc)


def rank_candidates(
    candidates: list[DispatchCandidate] | tuple[DispatchCandidate, ...],
) -> tuple[DispatchCandidate, ...]:
    return tuple(
        sorted(
            candidates,
            key=lambda candidate: (
                -candidate.reliability_score,
                candidate.fairness_cursor or _MIN_CURSOR,
                str(candidate.master_profile_id),
            ),
        )
    )
