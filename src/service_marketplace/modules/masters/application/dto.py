"""Masters application DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus


@dataclass(frozen=True, slots=True)
class MasterProfileSnapshot:
    id: UUID
    user_id: UUID
    lifecycle_status: MasterLifecycleStatus
    availability_status: MasterAvailabilityStatus
    public_display_name: str | None = None
    reliability_score_current: int = 0
    public_rating_avg: float = 0.0
    public_rating_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class SetMasterLifecycleCommand:
    master_profile_id: UUID
    target_status: MasterLifecycleStatus
    actor_type: str = "admin"
    actor_ref: str | None = None
    reason: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class MasterLifecycleMutationResult:
    profile: MasterProfileSnapshot
