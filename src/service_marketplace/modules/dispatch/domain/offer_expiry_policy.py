"""Dispatch offer-expiry timing rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from service_marketplace.modules.dispatch.domain.errors import InvalidOfferExpiryPolicyError


@dataclass(frozen=True, slots=True)
class OfferExpiryPolicy:
    timeout_minutes: int


def validate_offer_expiry_policy(policy: OfferExpiryPolicy) -> None:
    if policy.timeout_minutes <= 0:
        raise InvalidOfferExpiryPolicyError("Dispatch offer-expiry timeout_minutes must be positive.")


def calculate_offer_expires_at(*, offered_at: datetime, timeout_minutes: int) -> datetime:
    policy = OfferExpiryPolicy(timeout_minutes=timeout_minutes)
    validate_offer_expiry_policy(policy)
    return offered_at + timedelta(minutes=policy.timeout_minutes)
