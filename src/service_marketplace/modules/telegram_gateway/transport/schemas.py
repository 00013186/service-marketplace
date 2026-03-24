"""Telegram transport schemas and response instructions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field


class TelegramUserPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None


class TelegramChatPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    type: str | None = None


class TelegramMessagePayload(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    message_id: int
    from_user: TelegramUserPayload = Field(alias="from")
    chat: TelegramChatPayload
    text: str | None = None


class TelegramCallbackQueryPayload(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    from_user: TelegramUserPayload = Field(alias="from")
    data: str | None = None
    message: TelegramMessagePayload | None = None


class TelegramUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    update_id: int
    message: TelegramMessagePayload | None = None
    callback_query: TelegramCallbackQueryPayload | None = None


class SendMessagePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    chat_id: int
    text: str
    parse_mode: str | None = None
    reply_markup: Mapping[str, Any] | None = None


class EditMessageTextPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    chat_id: int
    message_id: int
    text: str
    parse_mode: str | None = None
    reply_markup: Mapping[str, Any] | None = None


class AnswerCallbackQueryPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    callback_query_id: str
    text: str | None = None
    show_alert: bool = False


@dataclass(frozen=True, slots=True)
class TelegramMessageInstruction:
    chat_id: int
    text: str
    parse_mode: str | None = None
    reply_markup: Mapping[str, Any] | None = None
    edit_message_id: int | None = None


@dataclass(frozen=True, slots=True)
class TelegramCallbackInstruction:
    callback_query_id: str
    text: str | None = None
    show_alert: bool = False


@dataclass(frozen=True, slots=True)
class TelegramResponsePlan:
    messages: tuple[TelegramMessageInstruction, ...] = field(default_factory=tuple)
    callback: TelegramCallbackInstruction | None = None