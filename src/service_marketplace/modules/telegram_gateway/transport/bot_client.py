"""Telegram Bot API client."""

from __future__ import annotations

from typing import Any

import httpx

from service_marketplace.modules.telegram_gateway.transport.schemas import (
    AnswerCallbackQueryPayload,
    EditMessageTextPayload,
    SendMessagePayload,
    TelegramMessageInstruction,
    TelegramResponsePlan,
)


class TelegramBotClient:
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

    def execute_response_plan(self, plan: TelegramResponsePlan) -> None:
        if plan.callback is not None:
            self.answer_callback_query(
                callback_query_id=plan.callback.callback_query_id,
                text=plan.callback.text,
                show_alert=plan.callback.show_alert,
            )
        for message in plan.messages:
            if message.edit_message_id is not None:
                self.edit_message_text(message)
            else:
                self.send_message(message)

    def send_message(self, message: TelegramMessageInstruction) -> None:
        payload = SendMessagePayload(
            chat_id=message.chat_id,
            text=message.text,
            parse_mode=message.parse_mode,
            reply_markup=message.reply_markup,
        )
        self._post("sendMessage", payload.model_dump(exclude_none=True))

    def edit_message_text(self, message: TelegramMessageInstruction) -> None:
        payload = EditMessageTextPayload(
            chat_id=message.chat_id,
            message_id=message.edit_message_id,
            text=message.text,
            parse_mode=message.parse_mode,
            reply_markup=message.reply_markup,
        )
        self._post("editMessageText", payload.model_dump(exclude_none=True))

    def answer_callback_query(
        self,
        *,
        callback_query_id: str,
        text: str | None = None,
        show_alert: bool = False,
    ) -> None:
        payload = AnswerCallbackQueryPayload(
            callback_query_id=callback_query_id,
            text=text,
            show_alert=show_alert,
        )
        self._post("answerCallbackQuery", payload.model_dump(exclude_none=True))

    def _post(self, method: str, payload: dict[str, Any]) -> None:
        response = self._client.post(method, json=payload)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok", False):
            raise RuntimeError(f"Telegram Bot API call failed for {method}.")