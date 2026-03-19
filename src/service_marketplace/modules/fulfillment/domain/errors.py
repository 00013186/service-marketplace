"""Fulfillment-specific domain errors."""

from __future__ import annotations

from service_marketplace.common.errors import StateConflictError, ValidationError


class FulfillmentError(StateConflictError):
    """Base error for fulfillment failures."""


class InvalidMasterActionError(ValidationError):
    """Raised when a master action is unknown or unsupported."""


class ActionNotAllowedForOrderStateError(FulfillmentError):
    """Raised when a meaningful action is not allowed for the current order status."""


class AssignmentMismatchError(ValidationError):
    """Raised when the acting master does not match the active assignment."""
