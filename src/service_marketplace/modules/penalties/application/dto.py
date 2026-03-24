"""Penalties application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.dispatch.public import RevokeAssignmentResult
from service_marketplace.modules.penalties.domain.rule_resolution import ResolvedPenaltyRule


@dataclass(frozen=True, slots=True)
class PenaltyRuleSnapshot:
    id: UUID
    rule_code: str
    is_active: bool
    description: str | None = None
    threshold_minutes: int | None = None
    reliability_delta: int | None = None
    config_json: Mapping[str, Any] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class PenaltyEventSnapshot:
    id: UUID
    penalty_rule_id: UUID | None
    order_id: UUID
    master_profile_id: UUID
    order_assignment_id: UUID | None
    rule_code: str
    rule_snapshot_json: Mapping[str, Any] | None
    created_at: datetime | None = None
    waived_at: datetime | None = None
    waive_reason: str | None = None


@dataclass(frozen=True, slots=True)
class DueInactivityTargetSnapshot:
    order_id: UUID
    assignment_id: UUID
    master_profile_id: UUID
    next_master_action_due_at: datetime


@dataclass(frozen=True, slots=True)
class ResolvePenaltyRuleCommand:
    rule_code: str


@dataclass(frozen=True, slots=True)
class ResolvePenaltyRuleResult:
    resolved_rule: ResolvedPenaltyRule


@dataclass(frozen=True, slots=True)
class ResolveAssignmentDeadlineCommand:
    accepted_at: datetime


@dataclass(frozen=True, slots=True)
class ResolveAssignmentDeadlineResult:
    next_master_action_due_at: datetime


@dataclass(frozen=True, slots=True)
class ApplyPenaltyCommand:
    rule_code: str
    order_id: UUID
    master_profile_id: UUID
    order_assignment_id: UUID | None
    applied_at: datetime
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ApplyPenaltyResult:
    penalty_event: PenaltyEventSnapshot
    resolved_rule: ResolvedPenaltyRule


@dataclass(frozen=True, slots=True)
class ApplyInactivityPenaltyCommand:
    order_id: UUID
    assignment_id: UUID
    applied_at: datetime
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ApplyInactivityPenaltyResult:
    penalty_event: PenaltyEventSnapshot
    resolved_rule: ResolvedPenaltyRule
    revocation_result: RevokeAssignmentResult | None


@dataclass(frozen=True, slots=True)
class ProcessDueInactivityPenaltiesCommand:
    processed_at: datetime | None = None
    limit: int = 50
    actor_type: str = "system"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ProcessDueInactivityPenaltiesResult:
    scanned_targets: int
    applied_count: int
    skipped_count: int
    penalty_event_ids: tuple[UUID, ...] = ()


@dataclass(frozen=True, slots=True)
class WaivePenaltyCommand:
    penalty_event_id: UUID
    waived_at: datetime
    reason: str
    actor_type: str = "admin"
    actor_ref: str | None = None
    event_payload: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class WaivePenaltyResult:
    penalty_event: PenaltyEventSnapshot


@dataclass(frozen=True, slots=True)
class OutboundPenaltyEvent:
    event_type: str
    aggregate_type: str
    channel: str
    recipient_ref: str
    aggregate_id: UUID
    payload: Mapping[str, Any] = field(default_factory=dict)
