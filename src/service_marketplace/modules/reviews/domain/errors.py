"""Review domain error types."""

from __future__ import annotations

from service_marketplace.common.errors import NotFoundError, StateConflictError, ValidationError


class ReviewError(ValidationError):
    """Base error for review-rule violations."""


class ReviewNotFoundError(NotFoundError):
    """Raised when a review cannot be found."""


class DuplicateReviewError(StateConflictError):
    """Raised when a completed order already has a review."""


class OrderNotCompletedForReviewError(StateConflictError):
    """Raised when review submission is attempted before order completion."""


class ReviewClientMismatchError(StateConflictError):
    """Raised when the acting client does not own the reviewable order."""


class ReviewEditWindowExpiredError(StateConflictError):
    """Raised when the 24-hour review edit window has expired."""


class ReviewModerationStateError(StateConflictError):
    """Raised when a review moderation transition is invalid."""


class ReviewLatestVersionMismatchError(StateConflictError):
    """Raised when the stored latest review version cannot be moderated safely."""
