"""Dispatch-specific domain errors."""

from __future__ import annotations

from service_marketplace.common.errors import ConcurrencyConflictError, NotFoundError, StateConflictError, ValidationError


class DispatchError(StateConflictError):
    """Base error for dispatch failures."""


class NoEligibleMastersError(DispatchError):
    """Raised when no eligible masters remain for dispatch."""


class OfferNotAvailableError(DispatchError):
    """Raised when an order offer can no longer be accepted."""


class AssignmentConflictError(ConcurrencyConflictError):
    """Raised when an order or master already has an active assignment."""


class MasterNotEligibleError(ValidationError):
    """Raised when a master is not eligible for the target order."""


class AssignmentNotFoundError(NotFoundError):
    """Raised when an active assignment cannot be found."""


class DispatchPolicyNotFoundError(NotFoundError):
    """Raised when a required dispatch policy is not configured."""


class InvalidOfferExpiryPolicyError(ValidationError):
    """Raised when the configured offer-expiry policy is invalid."""
