"""Pure moderation transition rules for reviews."""

from __future__ import annotations

from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus
from service_marketplace.modules.reviews.domain.errors import ReviewModerationStateError


_ALLOWED_TARGET_STATUSES = frozenset({
    ReviewModerationStatus.APPROVED,
    ReviewModerationStatus.HIDDEN,
})


def assert_moderation_transition_allowed(
    current: ReviewModerationStatus,
    target: ReviewModerationStatus,
) -> None:
    if target not in _ALLOWED_TARGET_STATUSES:
        raise ReviewModerationStateError(f"Unsupported review moderation status: {target.value}.")
    if current == target:
        raise ReviewModerationStateError(
            f"Review moderation is already {current.value}."
        )
