"""Redis-backed ephemeral Telegram conversation state adapter."""

from __future__ import annotations

import json
from uuid import UUID

from redis import Redis

from service_marketplace.modules.telegram_gateway.application.dto import OrderCreationDraft


class RedisConversationStateStore:
    def __init__(self, redis_client: Redis, *, key_prefix: str = "telegram:order_creation") -> None:
        self._redis = redis_client
        self._key_prefix = key_prefix

    def load_order_creation_draft(self, chat_id: int) -> OrderCreationDraft | None:
        raw = self._redis.get(self._key(chat_id))
        if raw is None:
            return None
        payload = json.loads(raw)
        return OrderCreationDraft(
            step=payload["step"],
            service_category_id=UUID(payload["service_category_id"]) if payload.get("service_category_id") else None,
            service_area_id=UUID(payload["service_area_id"]) if payload.get("service_area_id") else None,
            description=payload.get("description"),
            budget_note=payload.get("budget_note"),
            address_text=payload.get("address_text"),
        )

    def save_order_creation_draft(self, chat_id: int, draft: OrderCreationDraft, *, ttl_seconds: int) -> None:
        payload = json.dumps(
            {
                "step": draft.step,
                "service_category_id": str(draft.service_category_id) if draft.service_category_id else None,
                "service_area_id": str(draft.service_area_id) if draft.service_area_id else None,
                "description": draft.description,
                "budget_note": draft.budget_note,
                "address_text": draft.address_text,
            }
        )
        self._redis.set(self._key(chat_id), payload, ex=ttl_seconds)

    def clear_order_creation_draft(self, chat_id: int) -> None:
        self._redis.delete(self._key(chat_id))

    def _key(self, chat_id: int) -> str:
        return f"{self._key_prefix}:{chat_id}"