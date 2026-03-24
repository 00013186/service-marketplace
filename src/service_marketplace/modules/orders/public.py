"""Public orders service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.orders.application.dto import (
    AssignMasterCommand,
    CancelOrderCommand,
    CompleteOrderCommand,
    CreateOrderCommand,
    ExpireOrderCommand,
    ForceCancelOrderCommand,
    ForceReopenOrderCommand,
    OpenOrderForOffersCommand,
    OrderSnapshot,
    RecordMasterActivityCommand,
    ReopenAfterRevocationCommand,
    RequestClientConfirmationCommand,
    StartInProgressCommand,
)


class OrdersPublicService(Protocol):
    def get_order(
        self,
        order_id: UUID,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def create_order(
        self,
        command: CreateOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def open_for_offers(
        self,
        command: OpenOrderForOffersCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def assign_master(
        self,
        command: AssignMasterCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def record_master_activity(
        self,
        command: RecordMasterActivityCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def mark_in_progress(
        self,
        command: StartInProgressCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def mark_waiting_client_confirmation(
        self,
        command: RequestClientConfirmationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def complete_order(
        self,
        command: CompleteOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def expire_order(
        self,
        command: ExpireOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def reopen_after_assignment_revocation(
        self,
        command: ReopenAfterRevocationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def cancel_order(
        self,
        command: CancelOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def force_cancel_order(
        self,
        command: ForceCancelOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...

    def force_reopen_order(
        self,
        command: ForceReopenOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        ...
