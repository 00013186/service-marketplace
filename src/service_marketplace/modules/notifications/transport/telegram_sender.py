"""Telegram outbound notification sender."""

from __future__ import annotations

from typing import Any

import httpx

from service_marketplace.modules.notifications.application.dto import NotificationDeliveryInstruction


class TelegramNotificationSender:
    def __init__(
        self,
        *,
        bot_token: str,
        api_base_url: str,
        timeout_seconds: float = 10.0,
    ) -> None:
        if not bot_token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured.")
        base_url = api_base_url.rstrip("/") + f"/bot{bot_token}/"
        self._client = httpx.Client(base_url=base_url, timeout=timeout_seconds)

    def send(self, instruction: NotificationDeliveryInstruction) -> None:
        payload: dict[str, Any] = {
            "chat_id": instruction.chat_id,
            "text": instruction.text,
        }
        if instruction.parse_mode is not None:
            payload["parse_mode"] = instruction.parse_mode
        response = self._client.post("sendMessage", json=payload)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok", False):
            raise RuntimeError("Telegram notification delivery failed.")
