"""Reliability application services."""

from __future__ import annotations

from typing import Callable, TypeVar
from uuid import uuid4

from service_marketplace.common.clock import Clock, SystemClock
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.application.dto import (
    ApplyReliabilityDeltaCommand,
    ApplyReliabilityDeltaResult,
    RebuildReliabilityScoreCommand,
    RebuildReliabilityScoreResult,
    ReliabilityLedgerEntrySnapshot,
    ReliabilityPolicySnapshot,
    ReliabilityScoreSnapshot,
)
from service_marketplace.modules.reliability.application.ports import (
    AuditPort,
    ReliabilityLedgerStorePort,
    ReliabilityProjectionPort,
    ReliabilitySettingsReaderPort,
    ReliabilitySnapshotStorePort,
    ReliabilityUnitOfWorkFactory,
)
from service_marketplace.modules.reliability.domain.score_policy import (
    ReliabilityPolicySettings,
    rebuild_score_from_deltas,
    validate_policy_settings,
)


T = TypeVar("T")


class ReliabilityService:
    def __init__(
        self,
        *,
        ledger_store: ReliabilityLedgerStorePort,
        snapshot_store: ReliabilitySnapshotStorePort,
        projection: ReliabilityProjectionPort,
        settings_reader: ReliabilitySettingsReaderPort,
        audit: AuditPort,
        uow_factory: ReliabilityUnitOfWorkFactory,
        clock: Clock | None = None,
    ) -> None:
        self._ledger_store = ledger_store
        self._snapshot_store = snapshot_store
        self._projection = projection
        self._settings_reader = settings_reader
        self._audit = audit
        self._uow_factory = uow_factory
        self._clock = clock or SystemClock()

    def apply_delta(
        self,
        command: ApplyReliabilityDeltaCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyReliabilityDeltaResult:
        def operation(active_uow: UnitOfWork) -> ApplyReliabilityDeltaResult:
            recorded_at = command.recorded_at or self._clock.now()
            settings = self._settings_reader.get_policy_settings(active_uow)
            validate_policy_settings(settings)
            existing_entries = self._ledger_store.list_for_master(active_uow, command.master_profile_id)
            ledger_entry = ReliabilityLedgerEntrySnapshot(
                id=uuid4(),
                master_profile_id=command.master_profile_id,
                source_type=command.source_type,
                source_id=command.source_id,
                delta=command.delta,
                note=command.note,
                created_at=recorded_at,
            )
            self._ledger_store.add(active_uow, ledger_entry)
            score_snapshot = self._build_score_snapshot(
                master_profile_id=command.master_profile_id,
                deltas=tuple(entry.delta for entry in existing_entries) + (command.delta,),
                settings=settings,
                captured_at=recorded_at,
            )
            self._snapshot_store.add(active_uow, score_snapshot)
            self._projection.update_reliability_score(
                active_uow,
                master_profile_id=command.master_profile_id,
                score=score_snapshot.score,
            )
            self._write_audit(
                active_uow,
                event_name="reliability.delta_applied",
                aggregate_id=command.master_profile_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return ApplyReliabilityDeltaResult(
                ledger_entry=ledger_entry,
                score_snapshot=score_snapshot,
                policy=self._policy_snapshot(settings),
            )

        return self._run_in_uow(uow, operation)

    def rebuild_score(
        self,
        command: RebuildReliabilityScoreCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RebuildReliabilityScoreResult:
        def operation(active_uow: UnitOfWork) -> RebuildReliabilityScoreResult:
            recorded_at = command.recorded_at or self._clock.now()
            settings = self._settings_reader.get_policy_settings(active_uow)
            validate_policy_settings(settings)
            existing_entries = self._ledger_store.list_for_master(active_uow, command.master_profile_id)
            score_snapshot = self._build_score_snapshot(
                master_profile_id=command.master_profile_id,
                deltas=tuple(entry.delta for entry in existing_entries),
                settings=settings,
                captured_at=recorded_at,
            )
            self._snapshot_store.add(active_uow, score_snapshot)
            self._projection.update_reliability_score(
                active_uow,
                master_profile_id=command.master_profile_id,
                score=score_snapshot.score,
            )
            self._write_audit(
                active_uow,
                event_name="reliability.score_rebuilt",
                aggregate_id=command.master_profile_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return RebuildReliabilityScoreResult(
                score_snapshot=score_snapshot,
                policy=self._policy_snapshot(settings),
            )

        return self._run_in_uow(uow, operation)

    def _build_score_snapshot(
        self,
        *,
        master_profile_id,
        deltas: tuple[int, ...],
        settings: ReliabilityPolicySettings,
        captured_at,
    ) -> ReliabilityScoreSnapshot:
        score = rebuild_score_from_deltas(deltas, settings)
        return ReliabilityScoreSnapshot(
            id=uuid4(),
            master_profile_id=master_profile_id,
            score=score,
            captured_at=captured_at,
        )

    def _policy_snapshot(self, settings: ReliabilityPolicySettings) -> ReliabilityPolicySnapshot:
        return ReliabilityPolicySnapshot(
            baseline_score=settings.baseline_score,
            min_score=settings.min_score,
            max_score=settings.max_score,
        )

    def _write_audit(
        self,
        active_uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_id,
        actor_type: str | None,
        actor_ref: str | None,
        payload,
    ) -> None:
        self._audit.write(
            active_uow,
            event_name=event_name,
            aggregate_type="reliability",
            aggregate_id=aggregate_id,
            actor_type=actor_type,
            actor_ref=actor_ref,
            payload=payload,
        )

    def _run_in_uow(self, uow: UnitOfWork | None, operation: Callable[[UnitOfWork], T]) -> T:
        if uow is not None:
            return operation(uow)
        with self._uow_factory() as managed_uow:
            result = operation(managed_uow)
            managed_uow.commit()
            return result