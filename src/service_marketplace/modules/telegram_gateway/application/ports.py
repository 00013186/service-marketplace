"""Telegram gateway application dependency ports."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWorkFactory
from service_marketplace.modules.dispatch.public import DispatchPublicService
from service_marketplace.modules.orders.public import OrdersPublicService
from service_marketplace.modules.telegram_gateway.application.dto import (
    CatalogOption,
    ClientOrderStatusView,
    MasterOfferDetail,
    MasterOfferSummary,
    OrderCreationDraft,
    ServiceAreaOption,
    TelegramActorContext,
)


class ProcessedUpdateStorePort(Protocol):
    def has_processed(self, update_id: int) -> bool:
        ...

    def mark_processed(self, update_id: int, *, update_type: str, processed_at: datetime) -> None:
        ...


class ConversationStateStorePort(Protocol):
    def load_order_creation_draft(self, chat_id: int) -> OrderCreationDraft | None:
        ...

    def save_order_creation_draft(self, chat_id: int, draft: OrderCreationDraft, *, ttl_seconds: int) -> None:
        ...

    def clear_order_creation_draft(self, chat_id: int) -> None:
        ...


class TelegramQueryPort(Protocol):
    def resolve_actor(self, *, telegram_user_id: int, chat_id: int | None) -> TelegramActorContext | None:
        ...

    def list_service_categories(self) -> tuple[CatalogOption, ...]:
        ...

    def list_service_areas(self) -> tuple[ServiceAreaOption, ...]:
        ...

    def get_service_category(self, service_category_id: UUID) -> CatalogOption | None:
        ...

    def get_service_area(self, service_area_id: UUID) -> ServiceAreaOption | None:
        ...

    def get_client_latest_order_status(self, client_profile_id: UUID) -> ClientOrderStatusView | None:
        ...

    def list_master_pending_offers(self, master_profile_id: UUID) -> tuple[MasterOfferSummary, ...]:
        ...

    def get_master_offer(self, *, master_profile_id: UUID, offer_id: UUID) -> MasterOfferDetail | None:
        ...


class OrdersServicePort(OrdersPublicService, Protocol):
    pass


class DispatchServicePort(DispatchPublicService, Protocol):
    pass


class TelegramGatewayUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass