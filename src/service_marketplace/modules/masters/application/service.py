"""Executable masters lifecycle service."""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, TypeVar

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.masters.application.dto import (
    MasterLifecycleMutationResult,
    MasterProfileSnapshot,
    SetMasterLifecycleCommand,
)
from service_marketplace.modules.masters.application.ports import AuditPort, MasterProfileStorePort, MastersUnitOfWorkFactory
from service_marketplace.modules.masters.domain.errors import MasterProfileNotFoundError
from service_marketplace.modules.masters.domain.lifecycle_policy import (
    assert_admin_transition_allowed,
    availability_after_lifecycle_change,
)


T = TypeVar("T")


class MastersService:
    def __init__(
        self,
        *,
        profile_store: MasterProfileStorePort,
        audit: AuditPort,
        uow_factory: MastersUnitOfWorkFactory,
    ) -> None:
        self._profile_store = profile_store
        self._audit = audit
        self._uow_factory = uow_factory

    def get_master_profile(
        self,
        master_profile_id,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> MasterProfileSnapshot:
        profile = self._profile_store.get(uow, master_profile_id, for_update=for_update)
        if profile is None:
            raise MasterProfileNotFoundError(f"Master profile {master_profile_id} was not found.")
        return profile

    def set_lifecycle_status(
        self,
        command: SetMasterLifecycleCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> MasterLifecycleMutationResult:
        def operation(active_uow: UnitOfWork) -> MasterLifecycleMutationResult:
            profile = self.get_master_profile(command.master_profile_id, for_update=True, uow=active_uow)
            assert_admin_transition_allowed(profile.lifecycle_status, command.target_status)
            updated_profile = replace(
                profile,
                lifecycle_status=command.target_status,
                availability_status=availability_after_lifecycle_change(command.target_status),
            )
            self._profile_store.save(active_uow, updated_profile)
            payload = {
                "previous_status": profile.lifecycle_status.value,
                "target_status": command.target_status.value,
            }
            if command.reason:
                payload["reason"] = command.reason
            if command.event_payload:
                payload.update(dict(command.event_payload))
            self._audit.write(
                active_uow,
                event_name="master.lifecycle_changed",
                aggregate_type="master_profile",
                aggregate_id=updated_profile.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=payload,
            )
            return MasterLifecycleMutationResult(profile=updated_profile)

        return self._run_in_uow(uow, operation)

    def _run_in_uow(self, uow: UnitOfWork | None, operation: Callable[[UnitOfWork], T]) -> T:
        if uow is not None:
            return operation(uow)
        with self._uow_factory() as managed_uow:
            try:
                result = operation(managed_uow)
            except Exception:
                managed_uow.rollback()
                raise
            managed_uow.commit()
            return result
