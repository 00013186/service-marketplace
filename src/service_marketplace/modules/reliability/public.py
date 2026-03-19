"""Public reliability service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.application.dto import (
    ApplyReliabilityDeltaCommand,
    ApplyReliabilityDeltaResult,
    RebuildReliabilityScoreCommand,
    RebuildReliabilityScoreResult,
)


class ReliabilityPublicService(Protocol):
    def apply_delta(
        self,
        command: ApplyReliabilityDeltaCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ApplyReliabilityDeltaResult:
        ...

    def rebuild_score(
        self,
        command: RebuildReliabilityScoreCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RebuildReliabilityScoreResult:
        ...