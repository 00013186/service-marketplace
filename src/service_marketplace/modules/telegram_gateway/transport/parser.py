"""Telegram webhook payload normalization."""

from __future__ import annotations

from service_marketplace.modules.telegram_gateway.application.dto import NormalizedTelegramUpdate
from service_marketplace.modules.telegram_gateway.transport.schemas import TelegramUpdatePayload


def parse_update(payload: TelegramUpdatePayload) -> NormalizedTelegramUpdate | None:
    if payload.callback_query is not None:
        callback = payload.callback_query
        chat_id = callback.message.chat.id if callback.message is not None else None
        message_id = callback.message.message_id if callback.message is not None else None
        return NormalizedTelegramUpdate(
            update_id=payload.update_id,
            update_type="callback_query",
            telegram_user_id=callback.from_user.id,
            chat_id=chat_id,
            message_id=message_id,
            callback_query_id=callback.id,
            callback_data=callback.data,
        )

    if payload.message is not None:
        message = payload.message
        return NormalizedTelegramUpdate(
            update_id=payload.update_id,
            update_type="message",
            telegram_user_id=message.from_user.id,
            chat_id=message.chat.id,
            message_id=message.message_id,
            text=message.text,
        )

    return None