"""Telegram command and callback routing."""

from __future__ import annotations

from service_marketplace.modules.telegram_gateway.application.dto import NormalizedTelegramUpdate
from service_marketplace.modules.telegram_gateway.transport.callback_data import (
    OFFER_ACCEPT,
    OFFER_VIEW,
    ORDER_ADDRESS_SKIP,
    ORDER_AREA,
    ORDER_BUDGET_SKIP,
    ORDER_CATEGORY,
    ORDER_CONFIRM,
    decode_callback,
)
from service_marketplace.modules.telegram_gateway.transport.client_handlers import ClientHandlers
from service_marketplace.modules.telegram_gateway.transport.master_handlers import MasterHandlers
from service_marketplace.modules.telegram_gateway.transport.schemas import (
    TelegramCallbackInstruction,
    TelegramResponsePlan,
)


class TelegramTransportRouter:
    def __init__(self, *, client_handlers: ClientHandlers, master_handlers: MasterHandlers) -> None:
        self._client_handlers = client_handlers
        self._master_handlers = master_handlers

    def dispatch(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        if update.callback_data is not None:
            return self._dispatch_callback(update)

        command = self._extract_command(update.text)
        if command == "/start":
            return self._client_handlers.handle_start(update)
        if command == "/new_order":
            return self._client_handlers.handle_new_order(update)
        if command == "/status":
            return self._client_handlers.handle_status(update)
        if command == "/offers":
            return self._master_handlers.handle_offers(update)
        return self._client_handlers.handle_text(update)

    def _dispatch_callback(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        decoded = decode_callback(update.callback_data)
        if decoded is None:
            return self._unsupported_callback(update)
        if decoded.prefix in {ORDER_CATEGORY, ORDER_AREA, ORDER_BUDGET_SKIP, ORDER_ADDRESS_SKIP, ORDER_CONFIRM}:
            return self._client_handlers.handle_order_callback(update, decoded)
        if decoded.prefix in {OFFER_VIEW, OFFER_ACCEPT}:
            return self._master_handlers.handle_offer_callback(update, decoded)
        return self._unsupported_callback(update)

    @staticmethod
    def _extract_command(text: str | None) -> str | None:
        if not text:
            return None
        token = text.strip().split(maxsplit=1)[0].lower()
        if not token.startswith("/"):
            return None
        return token.split("@", 1)[0]

    @staticmethod
    def _unsupported_callback(update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        callback = None
        if update.callback_query_id is not None:
            callback = TelegramCallbackInstruction(
                callback_query_id=update.callback_query_id,
                text="Unsupported action.",
                show_alert=True,
            )
        return TelegramResponsePlan(callback=callback)