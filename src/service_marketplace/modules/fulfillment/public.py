"""Public fulfillment service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.fulfillment.application.dto import (
    FulfillmentActionResult,
    RecordMasterActionCommand,
    RequestClientConfirmationCommand,
)


class FulfillmentPublicService(Protocol):
    def record_master_action(
        self,
        command: RecordMasterActionCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> FulfillmentActionResult:
        ...

    def request_client_confirmation(
        self,
        command: RequestClientConfirmationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> FulfillmentActionResult:
        ...
