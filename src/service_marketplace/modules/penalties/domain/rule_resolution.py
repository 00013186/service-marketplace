"""Pure DB-backed penalty rule resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from uuid import UUID

from service_marketplace.modules.penalties.domain.errors import (
    InvalidPenaltyRuleConfigError,
    PenaltyRuleInactiveError,
)


@dataclass(frozen=True, slots=True)
class PenaltyRuleRecord:
    id: UUID
    rule_code: str
    is_active: bool
    description: str | None = None
    threshold_minutes: int | None = None
    reliability_delta: int | None = None
    config_json: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class ResolvedPenaltyRule:
    rule_id: UUID
    rule_code: str
    description: str | None
    threshold_minutes: int | None
    reliability_delta: int
    revokes_assignment: bool
    reopens_order: bool
    flags_admin_visibility: bool
    config_json: Mapping[str, Any]


def resolve_penalty_rule(rule: PenaltyRuleRecord) -> ResolvedPenaltyRule:
    if not rule.is_active:
        raise PenaltyRuleInactiveError(f"Penalty rule {rule.rule_code} is inactive.")
    if rule.threshold_minutes is not None and rule.threshold_minutes <= 0:
        raise InvalidPenaltyRuleConfigError("Penalty threshold_minutes must be positive when configured.")
    config_json = dict(rule.config_json or {})
    return ResolvedPenaltyRule(
        rule_id=rule.id,
        rule_code=rule.rule_code,
        description=rule.description,
        threshold_minutes=rule.threshold_minutes,
        reliability_delta=rule.reliability_delta or 0,
        revokes_assignment=bool(config_json.get("revokes_assignment", False)),
        reopens_order=bool(config_json.get("reopens_order", False)),
        flags_admin_visibility=bool(config_json.get("flags_admin_visibility", False)),
        config_json=config_json,
    )


def require_inactivity_side_effects(rule: ResolvedPenaltyRule) -> None:
    if rule.threshold_minutes is None:
        raise InvalidPenaltyRuleConfigError("Inactivity penalty rules must define threshold_minutes.")
    if not rule.revokes_assignment:
        raise InvalidPenaltyRuleConfigError("Inactivity penalty rules must revoke the active assignment.")
    if not rule.reopens_order:
        raise InvalidPenaltyRuleConfigError("Inactivity penalty rules must reopen the order after revocation.")