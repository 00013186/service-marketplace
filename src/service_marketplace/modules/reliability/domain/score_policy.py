"""Deterministic internal reliability score rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from service_marketplace.modules.reliability.domain.errors import InvalidReliabilityPolicyError


@dataclass(frozen=True, slots=True)
class ReliabilityPolicySettings:
    baseline_score: int = 50
    min_score: int = 0
    max_score: int = 100


def validate_policy_settings(settings: ReliabilityPolicySettings) -> None:
    if settings.min_score > settings.max_score:
        raise InvalidReliabilityPolicyError("Reliability policy minimum score cannot exceed maximum score.")
    if settings.baseline_score < settings.min_score or settings.baseline_score > settings.max_score:
        raise InvalidReliabilityPolicyError("Reliability baseline score must be within configured bounds.")


def clamp_score(score: int, settings: ReliabilityPolicySettings) -> int:
    validate_policy_settings(settings)
    return min(settings.max_score, max(settings.min_score, score))


def rebuild_score_from_deltas(deltas: Iterable[int], settings: ReliabilityPolicySettings) -> int:
    validate_policy_settings(settings)
    current = settings.baseline_score
    for delta in deltas:
        current = clamp_score(current + delta, settings)
    return current