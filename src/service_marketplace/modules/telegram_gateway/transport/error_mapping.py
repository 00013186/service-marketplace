"""Transport-safe exception mapping for Telegram responses."""

from __future__ import annotations

from service_marketplace.common.errors import ConcurrencyConflictError, NotFoundError, ServiceMarketplaceError, StateConflictError, ValidationError
from service_marketplace.modules.telegram_gateway.application.dto import NormalizedTelegramUpdate
from service_marketplace.modules.telegram_gateway.transport.schemas import (
    TelegramCallbackInstruction,
    TelegramMessageInstruction,
    TelegramResponsePlan,
)


def build_error_response_plan(
    update: NormalizedTelegramUpdate,
    error: Exception,
    *,
    default_parse_mode: str | None,
) -> TelegramResponsePlan:
    message = _map_message(error)
    callback = None
    if update.callback_query_id is not None:
        callback = TelegramCallbackInstruction(
            callback_query_id=update.callback_query_id,
            text=_map_callback_text(error, message),
            show_alert=True,
        )
    messages = ()
    if update.chat_id is not None:
        messages = (
            TelegramMessageInstruction(
                chat_id=update.chat_id,
                text=message,
                parse_mode=default_parse_mode,
            ),
        )
    return TelegramResponsePlan(messages=messages, callback=callback)


def _map_message(error: Exception) -> str:
    if isinstance(error, ValidationError):
        return str(error)
    if isinstance(error, NotFoundError):
        return "The requested record could not be found."
    if isinstance(error, ConcurrencyConflictError):
        return "This action was already handled elsewhere. Refresh and try again."
    if isinstance(error, StateConflictError):
        return str(error)
    if isinstance(error, ServiceMarketplaceError):
        return "The action could not be completed right now."
    return "Unexpected error while handling the Telegram update."


def _map_callback_text(error: Exception, fallback: str) -> str:
    if isinstance(error, ConcurrencyConflictError):
        return "Already handled."
    if isinstance(error, ValidationError):
        return str(error)
    if isinstance(error, StateConflictError):
        return "Action unavailable."
    return fallback[:180]