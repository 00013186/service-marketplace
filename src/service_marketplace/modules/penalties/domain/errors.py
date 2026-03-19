"""Penalty domain error types."""

from __future__ import annotations

from service_marketplace.common.errors import NotFoundError, StateConflictError, ValidationError


class PenaltyError(ValidationError):
    """Base error for penalty-rule violations."""


class PenaltyRuleNotFoundError(NotFoundError):
    """Raised when a penalty rule cannot be found."""


class PenaltyRuleInactiveError(StateConflictError):
    """Raised when a penalty rule is inactive and cannot be applied."""


class InvalidPenaltyRuleConfigError(ValidationError):
    """Raised when a penalty rule configuration is incomplete or inconsistent."""


class PenaltyEventConflictError(StateConflictError):
    """Raised when a penalty event would duplicate an existing rule application."""


class PenaltyTargetMismatchError(StateConflictError):
    """Raised when a penalty target no longer matches the current order or assignment state."""