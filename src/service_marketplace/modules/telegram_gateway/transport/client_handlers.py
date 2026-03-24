"""Thin client-facing Telegram handlers."""

from __future__ import annotations

from service_marketplace.modules.telegram_gateway.application.service import TelegramGatewayService
from service_marketplace.modules.telegram_gateway.transport.callback_data import DecodedCallbackData
from service_marketplace.modules.telegram_gateway.transport.error_mapping import build_error_response_plan
from service_marketplace.modules.telegram_gateway.transport.formatters import render_gateway_result
from service_marketplace.modules.telegram_gateway.transport.schemas import TelegramResponsePlan
from service_marketplace.modules.telegram_gateway.application.dto import NormalizedTelegramUpdate


class ClientHandlers:
    def __init__(self, *, gateway_service: TelegramGatewayService, default_parse_mode: str | None) -> None:
        self._gateway_service = gateway_service
        self._default_parse_mode = default_parse_mode

    def handle_start(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        return self._run(update, lambda: self._gateway_service.handle_start(update))

    def handle_new_order(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        return self._run(update, lambda: self._gateway_service.handle_new_order(update))

    def handle_status(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        return self._run(update, lambda: self._gateway_service.handle_client_status(update))

    def handle_text(self, update: NormalizedTelegramUpdate) -> TelegramResponsePlan:
        return self._run(update, lambda: self._gateway_service.handle_client_text(update))

    def handle_order_callback(
        self,
        update: NormalizedTelegramUpdate,
        callback: DecodedCallbackData,
    ) -> TelegramResponsePlan:
        return self._run(
            update,
            lambda: self._gateway_service.handle_order_callback(
                update,
                action=callback.prefix,
                reference_id=callback.reference_id,
            ),
        )

    def _run(self, update: NormalizedTelegramUpdate, operation) -> TelegramResponsePlan:
        try:
            result = operation()
            return render_gateway_result(result, default_parse_mode=self._default_parse_mode)
        except Exception as exc:
            return build_error_response_plan(update, exc, default_parse_mode=self._default_parse_mode)