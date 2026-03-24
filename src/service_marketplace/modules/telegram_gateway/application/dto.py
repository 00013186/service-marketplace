"""Telegram gateway application DTOs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class NormalizedTelegramUpdate:
    update_id: int
    update_type: str
    telegram_user_id: int
    chat_id: int | None
    message_id: int | None = None
    text: str | None = None
    callback_query_id: str | None = None
    callback_data: str | None = None


@dataclass(frozen=True, slots=True)
class TelegramActorContext:
    telegram_user_id: int
    chat_id: int | None
    user_id: UUID | None
    client_profile_id: UUID | None
    master_profile_id: UUID | None
    display_name: str | None = None

    @property
    def is_client(self) -> bool:
        return self.client_profile_id is not None

    @property
    def is_master(self) -> bool:
        return self.master_profile_id is not None


@dataclass(frozen=True, slots=True)
class CatalogOption:
    id: UUID
    slug: str
    name: str


@dataclass(frozen=True, slots=True)
class ServiceAreaOption:
    id: UUID
    slug: str
    city_name: str
    district_name: str

    @property
    def label(self) -> str:
        return f"{self.city_name} - {self.district_name}"


@dataclass(frozen=True, slots=True)
class OrderCreationDraft:
    step: str
    service_category_id: UUID | None = None
    service_area_id: UUID | None = None
    description: str | None = None
    budget_note: str | None = None
    address_text: str | None = None


@dataclass(frozen=True, slots=True)
class ClientOrderStatusView:
    order_id: UUID
    status: str
    service_category_name: str
    service_area_name: str
    description: str
    budget_note: str | None = None
    address_text: str | None = None
    assigned_master_name: str | None = None
    next_master_action_due_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class MasterOfferSummary:
    offer_id: UUID
    order_id: UUID
    service_category_name: str
    service_area_name: str
    description_preview: str
    offered_at: datetime
    expires_at: datetime
    status: str


@dataclass(frozen=True, slots=True)
class MasterOfferDetail:
    offer_id: UUID
    order_id: UUID
    service_category_name: str
    service_area_name: str
    description: str
    budget_note: str | None
    address_text: str | None
    offered_at: datetime
    expires_at: datetime
    offer_status: str
    order_status: str


@dataclass(frozen=True, slots=True)
class GatewayScreen:
    kind: str
    chat_id: int
    message_id: int | None = None
    payload: Any = None


@dataclass(frozen=True, slots=True)
class CallbackNotice:
    callback_query_id: str
    text: str | None = None
    show_alert: bool = False


@dataclass(frozen=True, slots=True)
class GatewayResult:
    screens: tuple[GatewayScreen, ...] = field(default_factory=tuple)
    callback_notice: CallbackNotice | None = None
    draft_to_save: OrderCreationDraft | None = None
    clear_order_creation_draft: bool = False
    ignore_update: bool = False