"""Reliability application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.reliability.application.dto import (
    ReliabilityLedgerEntrySnapshot,
    ReliabilityScoreSnapshot,
)
from service_marketplace.modules.reliability.domain.score_policy import ReliabilityPolicySettings


class ReliabilityLedgerStorePort(Protocol):
    def add(self, uow: UnitOfWork, entry: ReliabilityLedgerEntrySnapshot) -> None:
        ...

    def list_for_master(self, uow: UnitOfWork | None, master_profile_id: UUID) -> tuple[ReliabilityLedgerEntrySnapshot, ...]:
        ...


class ReliabilitySnapshotStorePort(Protocol):
    def add(self, uow: UnitOfWork, snapshot: ReliabilityScoreSnapshot) -> None:
        ...


class ReliabilityProjectionPort(Protocol):
    def update_reliability_score(self, uow: UnitOfWork, *, master_profile_id: UUID, score: int) -> None:
        ...


class ReliabilitySettingsReaderPort(Protocol):
    def get_policy_settings(self, uow: UnitOfWork | None = None) -> ReliabilityPolicySettings:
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


class ReliabilityUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass