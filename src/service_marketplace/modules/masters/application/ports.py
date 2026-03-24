"""Masters application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.masters.application.dto import MasterProfileSnapshot


class MasterProfileStorePort(Protocol):
    def get(
        self,
        uow: UnitOfWork | None,
        master_profile_id: UUID,
        *,
        for_update: bool = False,
    ) -> MasterProfileSnapshot | None:
        ...

    def save(self, uow: UnitOfWork, profile: MasterProfileSnapshot) -> None:
        ...


class AuditPort(Protocol):
    def write(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_type: str,
        aggregate_id: UUID,
        actor_type: str | None,
        actor_ref: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> None:
        ...


class MastersUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass
