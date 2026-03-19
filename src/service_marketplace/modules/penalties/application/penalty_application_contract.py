"""Canonical penalty-application contract."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PenaltyApplicationContract:
    requires_single_transaction: bool = True
    requires_order_lock: bool = True
    requires_assignment_lock: bool = True
    recheck_inactivity_deadline_in_transaction: bool = True
    persist_rule_snapshot_with_event: bool = True
    append_penalty_event_before_reliability_update: bool = True
    apply_reliability_delta_before_assignment_side_effects: bool = True
    require_inactivity_rule_to_revoke_assignment: bool = True
    require_inactivity_rule_to_reopen_order: bool = True


DEFAULT_PENALTY_APPLICATION_CONTRACT = PenaltyApplicationContract()