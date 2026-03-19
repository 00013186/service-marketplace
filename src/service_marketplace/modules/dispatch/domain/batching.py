"""Dispatch batch-slicing rules."""

from __future__ import annotations

from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate


DEFAULT_BATCH_SIZE = 10


def select_next_batch(
    ranked_candidates: list[DispatchCandidate] | tuple[DispatchCandidate, ...],
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> tuple[DispatchCandidate, ...]:
    if batch_size <= 0:
        return tuple()
    return tuple(ranked_candidates[:batch_size])
