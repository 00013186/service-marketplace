"""Public penalties service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import (
    ApplyInactivityPenaltyCommand,
    ApplyInactivityPenaltyResult,
    ApplyPenaltyCommand,
    ApplyPenaltyResult,
    ProcessDueInactivityPenaltiesCommand,
    ProcessDueInactivityPenaltiesResult,
    ResolveAssignmentDeadlineCommand,
    ResolveAssignmentDeadlineResult,
    ResolvePenaltyRuleCommand,
    ResolvePenaltyRuleResult,
    WaivePenaltyCommand,
    WaivePenaltyResult,
)


class PenaltiesPublicService(Protocol):
    def resolve_rule(
        self,
        command: ResolvePenaltyRuleCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ResolvePenaltyRuleResult:
        ...

    def apply_penalty(
        self,
        command: ApplyPenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyPenaltyResult:
        ...

    def apply_inactivity_penalty(
        self,
        command: ApplyInactivityPenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyInactivityPenaltyResult:
        ...

    def process_due_inactivity_penalties(
        self,
        command: ProcessDueInactivityPenaltiesCommand,
    ) -> ProcessDueInactivityPenaltiesResult:
        ...

    def waive_penalty(
        self,
        command: WaivePenaltyCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> WaivePenaltyResult:
        ...


class PenaltyDeadlinePublicService(Protocol):
    def resolve_assignment_deadline(
        self,
        command: ResolveAssignmentDeadlineCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ResolveAssignmentDeadlineResult:
        ...
