"""Telegram message formatters and semantic result rendering."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from service_marketplace.modules.telegram_gateway.application.dto import (
    CatalogOption,
    ClientOrderStatusView,
    GatewayResult,
    GatewayScreen,
    MasterOfferDetail,
    MasterOfferSummary,
    OrderCreationDraft,
    ServiceAreaOption,
)
from service_marketplace.modules.telegram_gateway.transport.keyboards import build_screen_keyboard
from service_marketplace.modules.telegram_gateway.transport.schemas import (
    TelegramCallbackInstruction,
    TelegramMessageInstruction,
    TelegramResponsePlan,
)


def render_gateway_result(result: GatewayResult, *, default_parse_mode: str | None) -> TelegramResponsePlan:
    if result.ignore_update:
        return TelegramResponsePlan(
            callback=_build_callback_instruction(result),
        )

    messages = tuple(
        TelegramMessageInstruction(
            chat_id=screen.chat_id,
            text=format_screen(screen),
            parse_mode=default_parse_mode,
            reply_markup=build_screen_keyboard(screen),
            edit_message_id=None,
        )
        for screen in result.screens
    )
    return TelegramResponsePlan(
        messages=messages,
        callback=_build_callback_instruction(result),
    )


def format_screen(screen: GatewayScreen) -> str:
    if screen.kind == "start_menu":
        return _format_start_menu(screen.payload)
    if screen.kind == "order_select_category":
        return _format_select_category(screen.payload)
    if screen.kind == "order_select_area":
        return _format_select_area(screen.payload)
    if screen.kind == "order_enter_description":
        return "Send a short description of the work you need."
    if screen.kind == "order_enter_budget":
        return "Send a budget note, or use the button below to skip it."
    if screen.kind == "order_enter_address":
        return "Send the address or landmark for the job, or use the button below to skip it."
    if screen.kind == "order_confirm":
        return _format_order_confirmation(screen.payload)
    if screen.kind == "order_submitted":
        return _format_order_submitted(screen.payload)
    if screen.kind == "client_order_status":
        return _format_client_order_status(screen.payload)
    if screen.kind == "master_offer_list":
        return _format_master_offer_list(screen.payload)
    if screen.kind == "master_offer_detail":
        return _format_master_offer_detail(screen.payload)
    if screen.kind == "offer_accepted":
        return _format_offer_accepted(screen.payload)
    if screen.kind == "empty_state":
        return _format_empty_state(screen.payload)
    return "Unsupported Telegram screen."


def _format_start_menu(payload: Mapping[str, Any]) -> str:
    lines = ["Marketplace bot is ready."]
    if payload.get("is_client"):
        lines.append("Use /new_order to create an order and /status to view your latest order.")
        if payload.get("has_order_creation_draft"):
            lines.append("You also have an unfinished order draft in this chat.")
    if payload.get("is_master"):
        lines.append("Use /offers to view your pending offers.")
    if not payload.get("is_client") and not payload.get("is_master"):
        lines.append("Your Telegram account is linked, but no marketplace role is available yet.")
    return "\n".join(lines)


def _format_select_category(categories: tuple[CatalogOption, ...]) -> str:
    return "Choose the service category for your order."


def _format_select_area(service_areas: tuple[ServiceAreaOption, ...]) -> str:
    return "Choose the service area for your order."


def _format_order_confirmation(payload: Mapping[str, Any]) -> str:
    draft: OrderCreationDraft = payload["draft"]
    category: CatalogOption = payload["category"]
    service_area: ServiceAreaOption = payload["service_area"]
    return "\n".join(
        [
            "Review your order before submitting:",
            f"Category: {category.name}",
            f"Area: {service_area.label}",
            f"Description: {draft.description}",
            f"Budget note: {draft.budget_note or 'Not provided'}",
            f"Address: {draft.address_text or 'Not provided'}",
        ]
    )


def _format_order_submitted(payload: Mapping[str, Any]) -> str:
    order = payload["order"]
    category = payload.get("category")
    service_area = payload.get("service_area")
    dispatched_count = payload.get("dispatched_count", 0)
    category_name = category.name if category is not None else str(order.service_category_id)
    area_name = service_area.label if service_area is not None else str(order.service_area_id)
    lines = [
        "Order submitted.",
        f"Order ID: {order.id}",
        f"Category: {category_name}",
        f"Area: {area_name}",
        f"Status: {order.status.value}",
    ]
    if dispatched_count:
        lines.append(f"Initial dispatch batch created for {dispatched_count} master offer(s).")
    else:
        lines.append("The order is open, but no initial master offers were queued yet.")
    return "\n".join(lines)


def _format_client_order_status(view: ClientOrderStatusView) -> str:
    lines = [
        "Latest order status:",
        f"Order ID: {view.order_id}",
        f"Status: {view.status}",
        f"Category: {view.service_category_name}",
        f"Area: {view.service_area_name}",
        f"Description: {view.description}",
    ]
    if view.budget_note:
        lines.append(f"Budget note: {view.budget_note}")
    if view.address_text:
        lines.append(f"Address: {view.address_text}")
    if view.assigned_master_name:
        lines.append(f"Assigned master: {view.assigned_master_name}")
    if view.next_master_action_due_at:
        lines.append(f"Next master action due: {_format_datetime(view.next_master_action_due_at)}")
    if view.updated_at:
        lines.append(f"Updated at: {_format_datetime(view.updated_at)}")
    return "\n".join(lines)


def _format_master_offer_list(offers: tuple[MasterOfferSummary, ...]) -> str:
    if not offers:
        return "You do not have any pending offers right now."
    lines = ["Pending offers:"]
    for index, offer in enumerate(offers, start=1):
        lines.append(
            f"{index}. {offer.service_category_name} in {offer.service_area_name} - {offer.description_preview}"
        )
    return "\n".join(lines)


def _format_master_offer_detail(offer: MasterOfferDetail) -> str:
    lines = [
        "Offer details:",
        f"Offer ID: {offer.offer_id}",
        f"Order ID: {offer.order_id}",
        f"Category: {offer.service_category_name}",
        f"Area: {offer.service_area_name}",
        f"Description: {offer.description}",
        f"Budget note: {offer.budget_note or 'Not provided'}",
        f"Address: {offer.address_text or 'Not provided'}",
        f"Offer status: {offer.offer_status}",
        f"Order status: {offer.order_status}",
        f"Offered at: {_format_datetime(offer.offered_at)}",
        f"Expires at: {_format_datetime(offer.expires_at)}",
    ]
    return "\n".join(lines)


def _format_offer_accepted(payload: Mapping[str, Any]) -> str:
    result = payload["result"]
    return "\n".join(
        [
            "Offer accepted.",
            f"Order ID: {result.order.id}",
            f"Offer ID: {result.accepted_offer.id}",
            f"Assignment ID: {result.assignment.id}",
            f"Order status: {result.order.status.value}",
        ]
    )


def _format_empty_state(payload: Mapping[str, Any]) -> str:
    return "\n".join(filter(None, [payload.get("title"), payload.get("message")]))


def _format_datetime(value: datetime) -> str:
    utc_value = value.astimezone(timezone.utc)
    return utc_value.strftime("%Y-%m-%d %H:%M UTC")


def _build_callback_instruction(result: GatewayResult) -> TelegramCallbackInstruction | None:
    if result.callback_notice is None:
        return None
    return TelegramCallbackInstruction(
        callback_query_id=result.callback_notice.callback_query_id,
        text=result.callback_notice.text,
        show_alert=result.callback_notice.show_alert,
    )