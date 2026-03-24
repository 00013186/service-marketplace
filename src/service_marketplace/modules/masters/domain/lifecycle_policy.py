"""Pure admin lifecycle rules for masters."""

from __future__ import annotations

from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.masters.domain.errors import InvalidMasterLifecycleTransitionError


_ALLOWED_TRANSITIONS: dict[MasterLifecycleStatus, frozenset[MasterLifecycleStatus]] = {
    MasterLifecycleStatus.PENDING_APPLICATION: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.SUSPENDED,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.PENDING_VERIFICATION: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.SUSPENDED,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.ACTIVE: frozenset({
        MasterLifecycleStatus.SUSPENDED,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.PAUSED_BY_MASTER: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.SUSPENDED,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.TEMPORARILY_BLOCKED: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.SUSPENDED,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.SUSPENDED: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.DEACTIVATED,
    }),
    MasterLifecycleStatus.DEACTIVATED: frozenset({
        MasterLifecycleStatus.ACTIVE,
        MasterLifecycleStatus.SUSPENDED,
    }),
}


def assert_admin_transition_allowed(
    current: MasterLifecycleStatus,
    target: MasterLifecycleStatus,
) -> None:
    if target not in _ALLOWED_TRANSITIONS[current]:
        raise InvalidMasterLifecycleTransitionError(
            f"Master lifecycle transition is not allowed: {current.value} -> {target.value}."
        )


def availability_after_lifecycle_change(target: MasterLifecycleStatus) -> MasterAvailabilityStatus:
    # Admin lifecycle changes should not implicitly opt a master into active dispatch availability.
    return MasterAvailabilityStatus.OFFLINE
