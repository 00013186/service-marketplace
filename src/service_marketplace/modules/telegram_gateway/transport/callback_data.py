"""Telegram callback payload helpers."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


ORDER_CATEGORY = "order_category"
ORDER_AREA = "order_area"
ORDER_BUDGET_SKIP = "order_budget_skip"
ORDER_ADDRESS_SKIP = "order_address_skip"
ORDER_CONFIRM = "order_confirm"
OFFER_VIEW = "offer_view"
OFFER_ACCEPT = "offer_accept"


@dataclass(frozen=True, slots=True)
class DecodedCallbackData:
    prefix: str
    reference_id: str | None = None


def encode_callback(prefix: str, reference_id: UUID | str | None = None) -> str:
    if reference_id is None:
        return prefix
    return f"{prefix}:{reference_id}"


def decode_callback(data: str | None) -> DecodedCallbackData | None:
    if not data:
        return None
    if ":" not in data:
        return DecodedCallbackData(prefix=data)
    prefix, reference_id = data.split(":", 1)
    return DecodedCallbackData(prefix=prefix, reference_id=reference_id)