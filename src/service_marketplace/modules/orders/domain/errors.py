"""Order-specific domain errors."""

from __future__ import annotations

from service_marketplace.common.errors import NotFoundError, StateConflictError, ValidationError


class OrderError(StateConflictError):
    """Base error for order-domain failures."""


class OrderNotFoundError(NotFoundError):
    """Raised when an order cannot be found."""


class InvalidOrderTransitionError(OrderError):
    """Raised when an order transition is not allowed."""


class InvalidOrderStateError(OrderError):
    """Raised when an order is in an invalid state for the requested action."""


class OrderMasterMismatchError(ValidationError):
    """Raised when a master action does not match the assigned order owner."""


class InvalidAdminOrderOverrideError(OrderError):
    """Raised when an explicit admin override is not allowed for the current order state."""
