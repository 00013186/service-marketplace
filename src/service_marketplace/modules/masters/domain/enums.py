from enum import StrEnum


class MasterLifecycleStatus(StrEnum):
    PENDING_APPLICATION = "pending_application"
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    PAUSED_BY_MASTER = "paused_by_master"
    TEMPORARILY_BLOCKED = "temporarily_blocked"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class MasterAvailabilityStatus(StrEnum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
