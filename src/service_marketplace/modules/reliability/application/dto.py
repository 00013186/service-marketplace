"""Reliability application DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ReliabilityPolicySnapshot:
    baseline_score: int
    min_score: int
    max_score: int


@dataclass(frozen=True, slots=True)
class ReliabilityLedgerEntrySnapshot:
    id: UUID
    master_profile_id: UUID
    source_type: str
    source_id: str | None
    delta: int
    note: str | None
    created_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ReliabilityScoreSnapshot:
    id: UUID
    master_profile_id: UUID
    score: int
    captured_at: datetime


@dataclass(frozen=True, slots=True)
class ApplyReliabilityDeltaCommand:
    master_profile_id: UUID
    source_type: str
    delta: int
    source_id: str | None = None
    note: str | None = None
    recorded_at: datetime | None = None
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ApplyReliabilityDeltaResult:
    ledger_entry: ReliabilityLedgerEntrySnapshot
    score_snapshot: ReliabilityScoreSnapshot
    policy: ReliabilityPolicySnapshot


@dataclass(frozen=True, slots=True)
class RebuildReliabilityScoreCommand:
    master_profile_id: UUID
    recorded_at: datetime | None = None
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class RebuildReliabilityScoreResult:
    score_snapshot: ReliabilityScoreSnapshot
    policy: ReliabilityPolicySnapshot