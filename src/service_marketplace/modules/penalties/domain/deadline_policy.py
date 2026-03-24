"""Pure assignment inactivity deadline policy."""

from __future__ import annotations

from datetime import datetime, timedelta

from service_marketplace.modules.penalties.domain.errors import InvalidPenaltyRuleConfigError


def calculate_next_master_action_due_at(*, accepted_at: datetime, threshold_minutes: int | None) -> datetime:
    if threshold_minutes is None or threshold_minutes <= 0:
        raise InvalidPenaltyRuleConfigError(
            "Assignment inactivity deadline rules must define a positive threshold_minutes value."
        )
    return accepted_at + timedelta(minutes=threshold_minutes)