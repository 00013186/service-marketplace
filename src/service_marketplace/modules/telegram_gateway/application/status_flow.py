"""Telegram status presentation orchestration."""

from __future__ import annotations

from service_marketplace.common.errors import ValidationError
from service_marketplace.modules.telegram_gateway.application.dto import GatewayResult, GatewayScreen, NormalizedTelegramUpdate, TelegramActorContext
from service_marketplace.modules.telegram_gateway.application.ports import TelegramQueryPort


class StatusFlow:
    def __init__(self, *, query_port: TelegramQueryPort) -> None:
        self._query_port = query_port

    def show_client_status(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
    ) -> GatewayResult:
        if not actor.is_client or actor.client_profile_id is None:
            raise ValidationError("Only linked client accounts can view order status.")
        if update.chat_id is None:
            raise ValidationError("Telegram chat context is required.")

        status_view = self._query_port.get_client_latest_order_status(actor.client_profile_id)
        if status_view is None:
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="empty_state",
                        chat_id=update.chat_id,
                        message_id=update.message_id,
                        payload={
                            "title": "No orders yet",
                            "message": "Use /new_order to submit your first service request.",
                        },
                    ),
                ),
            )

        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="client_order_status",
                    chat_id=update.chat_id,
                    message_id=update.message_id,
                    payload=status_view,
                ),
            ),
        )