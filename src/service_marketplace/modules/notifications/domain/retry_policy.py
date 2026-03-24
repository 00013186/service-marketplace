"""Pure retry policy for outbound notifications."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True, slots=True)
class RetryDecision:
    should_retry: bool
    attempt_count: int
    next_available_at: datetime | None = None


def build_retry_decision(
    *,
    current_attempt_count: int,
    failed_at: datetime,
    max_attempts: int,
    base_delay_seconds: int,
) -> RetryDecision:
    if current_attempt_count >= max_attempts:
        return RetryDecision(should_retry=False, attempt_count=current_attempt_count)
    delay_seconds = base_delay_seconds * (2 ** max(0, current_attempt_count - 1))
    return RetryDecision(
        should_retry=True,
        attempt_count=current_attempt_count,
        next_available_at=failed_at + timedelta(seconds=delay_seconds),
    )
