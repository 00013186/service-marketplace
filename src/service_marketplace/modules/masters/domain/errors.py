"""Master lifecycle domain errors."""

from __future__ import annotations

from service_marketplace.common.errors import NotFoundError, StateConflictError


class MasterError(StateConflictError):
    """Base error for master lifecycle failures."""


class MasterProfileNotFoundError(NotFoundError):
    """Raised when a master profile cannot be found."""


class InvalidMasterLifecycleTransitionError(MasterError):
    """Raised when an admin lifecycle transition is not allowed."""
