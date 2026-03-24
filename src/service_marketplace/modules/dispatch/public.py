"""Public dispatch service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.application.dto import (
    AcceptOfferCommand,
    AcceptOfferResult,
    DispatchBatchCommand,
    DispatchBatchResult,
    OrderAssignmentSnapshot,
    ProcessDueOfferExpiriesCommand,
    ProcessDueOfferExpiriesResult,
    RevokeAssignmentCommand,
    RevokeAssignmentResult,
)


class DispatchPublicService(Protocol):
    def dispatch_initial_batch(
        self,
        command: DispatchBatchCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> DispatchBatchResult:
        ...

    def dispatch_next_batch(
        self,
        command: DispatchBatchCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> DispatchBatchResult:
        ...

    def process_due_offer_expiries(
        self,
        command: ProcessDueOfferExpiriesCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ProcessDueOfferExpiriesResult:
        ...

    def get_active_assignment(
        self,
        order_id: UUID,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> OrderAssignmentSnapshot | None:
        ...

    def accept_offer(
        self,
        command: AcceptOfferCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> AcceptOfferResult:
        ...

    def revoke_assignment(
        self,
        command: RevokeAssignmentCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RevokeAssignmentResult:
        ...
