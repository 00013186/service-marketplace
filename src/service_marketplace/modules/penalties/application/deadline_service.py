"""Executable penalties-backed deadline source for assignment acceptance."""

from __future__ import annotations

from datetime import datetime

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import (
    ResolveAssignmentDeadlineCommand,
    ResolveAssignmentDeadlineResult,
)
from service_marketplace.modules.penalties.application.ports import PenaltyRuleStorePort
from service_marketplace.modules.penalties.domain.deadline_policy import calculate_next_master_action_due_at


class PenaltyDeadlineService:
    def __init__(self, *, rule_store: PenaltyRuleStorePort) -> None:
        self._rule_store = rule_store

    def resolve_assignment_deadline(
        self,
        command: ResolveAssignmentDeadlineCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ResolveAssignmentDeadlineResult:
        rule = self._rule_store.get_single_active_inactivity_rule(uow)
        next_master_action_due_at = calculate_next_master_action_due_at(
            accepted_at=command.accepted_at,
            threshold_minutes=rule.threshold_minutes,
        )
        return ResolveAssignmentDeadlineResult(next_master_action_due_at=next_master_action_due_at)

    def resolve_next_master_action_due_at(
        self,
        *,
        accepted_at: datetime,
        uow: UnitOfWork | None = None,
    ) -> datetime:
        return self.resolve_assignment_deadline(
            ResolveAssignmentDeadlineCommand(accepted_at=accepted_at),
            uow=uow,
        ).next_master_action_due_at
