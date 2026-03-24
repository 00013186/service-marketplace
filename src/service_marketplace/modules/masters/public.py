"""Public masters service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.masters.application.dto import (
    MasterLifecycleMutationResult,
    MasterProfileSnapshot,
    SetMasterLifecycleCommand,
)


class MastersPublicService(Protocol):
    def get_master_profile(
        self,
        master_profile_id,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> MasterProfileSnapshot:
        ...

    def set_lifecycle_status(
        self,
        command: SetMasterLifecycleCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> MasterLifecycleMutationResult:
        ...
