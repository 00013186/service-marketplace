"""Reliability domain error types."""

from __future__ import annotations

from service_marketplace.common.errors import NotFoundError, StateConflictError, ValidationError


class ReliabilityError(ValidationError):
    """Base error for reliability-rule violations."""


class ReliabilityPolicyNotFoundError(NotFoundError):
    """Raised when reliability policy settings are unavailable."""


class InvalidReliabilityPolicyError(ValidationError):
    """Raised when reliability policy settings are invalid."""


class ReliabilityLedgerConflictError(StateConflictError):
    """Raised when a reliability ledger operation would violate the service contract."""