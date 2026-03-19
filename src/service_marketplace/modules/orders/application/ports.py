"""Orders application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.orders.application.dto import OrderEventRecord, OrderSnapshot, OutboundOrderEvent


class OrderStorePort(Protocol):
    def add(self, uow: UnitOfWork, order: OrderSnapshot) -> None:
        ...

    def get(self, uow: UnitOfWork | None, order_id: UUID, *, for_update: bool = False) -> OrderSnapshot | None:
        ...

    def save(self, uow: UnitOfWork, order: OrderSnapshot) -> None:
        ...


class OrderEventWriterPort(Protocol):
    def append(self, uow: UnitOfWork, event: OrderEventRecord) -> None:
        ...


class CatalogValidationPort(Protocol):
    def ensure_category_exists(self, service_category_id: UUID) -> None:
        ...

    def ensure_service_area_exists(self, service_area_id: UUID) -> None:
        ...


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
    def enqueue(self, uow: UnitOfWork, event: OutboundOrderEvent) -> None:
        ...


class OrdersUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass
