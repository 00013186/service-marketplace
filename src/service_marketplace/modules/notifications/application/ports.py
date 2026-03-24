"""Notifications application dependency ports."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.notifications.application.dto import NotificationDeliveryInstruction, OutboundEventSnapshot


class OutboundEventStorePort(Protocol):
    def claim_due_batch(
        self,
        uow: UnitOfWork,
        *,
        available_before: datetime,
        batch_size: int,
        lease_seconds: int,
    ) -> tuple[OutboundEventSnapshot, ...]:
        ...

    def mark_sent(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        sent_at: datetime,
        attempt_count: int,
    ) -> bool:
        ...

    def schedule_retry(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        available_at: datetime,
        error_text: str,
        attempt_count: int,
    ) -> bool:
        ...

    def mark_failed(
        self,
        uow: UnitOfWork,
        *,
        event_id: UUID,
        error_text: str,
        attempt_count: int,
    ) -> bool:
        ...


class DeliveryQueryPort(Protocol):
    def build_delivery(
        self,
        event: OutboundEventSnapshot,
        *,
        uow: UnitOfWork | None = None,
    ) -> NotificationDeliveryInstruction:
        ...


class TelegramSenderPort(Protocol):
    def send(self, instruction: NotificationDeliveryInstruction) -> None:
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


class NotificationsUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass
