"""Public penalties service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import (
    ApplyInactivityPenaltyCommand,
    ApplyInactivityPenaltyResult,
    ApplyPenaltyCommand,
    ApplyPenaltyResult,
    ResolvePenaltyRuleCommand,
    ResolvePenaltyRuleResult,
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