"""Fulfillment application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.dispatch.public import DispatchPublicService
from service_marketplace.modules.fulfillment.application.dto import OutboundFulfillmentEvent
from service_marketplace.modules.orders.public import OrdersPublicService


class AuditPort(Protocol):
    def write(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_type: str,
        aggregate_id: UUID,
        actor_type: str | None,
        actor_ref: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> None:
        ...


class OutboundEventPort(Protocol):
    def enqueue(self, uow: UnitOfWork, event: OutboundFulfillmentEvent) -> None:
        ...


class FulfillmentUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass


class OrdersServicePort(OrdersPublicService, Protocol):
    pass


class DispatchServicePort(DispatchPublicService, Protocol):
    pass
