"""Penalties application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.dispatch.public import DispatchPublicService
from service_marketplace.modules.orders.public import OrdersPublicService
from service_marketplace.modules.penalties.application.dto import (
    OutboundPenaltyEvent,
    PenaltyEventSnapshot,
    PenaltyRuleSnapshot,
)
from service_marketplace.modules.reliability.public import ReliabilityPublicService


class PenaltyRuleStorePort(Protocol):
    def get_by_code(self, uow: UnitOfWork | None, rule_code: str) -> PenaltyRuleSnapshot | None:
        ...


class PenaltyEventStorePort(Protocol):
    def add(self, uow: UnitOfWork, event: PenaltyEventSnapshot) -> None:
        ...

    def find_existing(
        self,
        uow: UnitOfWork | None,
        *,
        rule_code: str,
        order_id: UUID,
        order_assignment_id: UUID | None,
    ) -> PenaltyEventSnapshot | None:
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
    def enqueue(self, uow: UnitOfWork, event: OutboundPenaltyEvent) -> None:
        ...


class OrdersServicePort(OrdersPublicService, Protocol):
    pass


class DispatchServicePort(DispatchPublicService, Protocol):
    pass


class ReliabilityServicePort(ReliabilityPublicService, Protocol):
    pass


class PenaltiesUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass