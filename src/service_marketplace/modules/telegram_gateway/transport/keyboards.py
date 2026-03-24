"""Telegram keyboard builders."""

from __future__ import annotations

from typing import Any, Mapping

from service_marketplace.modules.telegram_gateway.application.dto import CatalogOption, GatewayScreen, MasterOfferDetail, MasterOfferSummary, ServiceAreaOption
from service_marketplace.modules.telegram_gateway.transport.callback_data import (
    OFFER_ACCEPT,
    OFFER_VIEW,
    ORDER_ADDRESS_SKIP,
    ORDER_AREA,
    ORDER_BUDGET_SKIP,
    ORDER_CATEGORY,
    ORDER_CONFIRM,
    encode_callback,
)


def build_screen_keyboard(screen: GatewayScreen) -> Mapping[str, Any] | None:
    if screen.kind == "start_menu":
        return _build_start_menu(screen.payload)
    if screen.kind == "order_select_category":
        return _build_category_keyboard(screen.payload)
    if screen.kind == "order_select_area":
        return _build_service_area_keyboard(screen.payload)
    if screen.kind == "order_enter_budget":
        return _build_inline_single_button("Skip budget note", encode_callback(ORDER_BUDGET_SKIP))
    if screen.kind == "order_enter_address":
        return _build_inline_single_button("Skip address", encode_callback(ORDER_ADDRESS_SKIP))
    if screen.kind == "order_confirm":
        return _build_inline_single_button("Submit order", encode_callback(ORDER_CONFIRM))
    if screen.kind == "master_offer_list":
        return _build_offer_list_keyboard(screen.payload)
    if screen.kind == "master_offer_detail":
        return _build_offer_detail_keyboard(screen.payload)
    return None


def _build_start_menu(payload: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    if payload is None:
        return None
    buttons: list[list[dict[str, str]]] = []
    primary_row: list[dict[str, str]] = []
    if payload.get("is_client"):
        primary_row.append({"text": "/new_order"})
        primary_row.append({"text": "/status"})
    if payload.get("is_master"):
        primary_row.append({"text": "/offers"})
    if primary_row:
        buttons.append(primary_row)
    if not buttons:
        return None
    return {
        "keyboard": buttons,
        "resize_keyboard": True,
    }


def _build_category_keyboard(categories: tuple[CatalogOption, ...]) -> Mapping[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": category.name, "callback_data": encode_callback(ORDER_CATEGORY, category.id)}]
            for category in categories
        ],
    }


def _build_service_area_keyboard(service_areas: tuple[ServiceAreaOption, ...]) -> Mapping[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": service_area.label, "callback_data": encode_callback(ORDER_AREA, service_area.id)}]
            for service_area in service_areas
        ],
    }


def _build_offer_list_keyboard(offers: tuple[MasterOfferSummary, ...]) -> Mapping[str, Any] | None:
    if not offers:
        return None
    return {
        "inline_keyboard": [
            [{"text": f"View {offer.service_category_name}", "callback_data": encode_callback(OFFER_VIEW, offer.offer_id)}]
            for offer in offers
        ],
    }


def _build_offer_detail_keyboard(offer: MasterOfferDetail) -> Mapping[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": "Accept offer", "callback_data": encode_callback(OFFER_ACCEPT, offer.offer_id)}],
        ],
    }


def _build_inline_single_button(text: str, callback_data: str) -> Mapping[str, Any]:
    return {
        "inline_keyboard": [[{"text": text, "callback_data": callback_data}]],
    }