from __future__ import annotations

from service_marketplace.modules.telegram_gateway.transport.parser import parse_update
from service_marketplace.modules.telegram_gateway.transport.schemas import TelegramUpdatePayload


def test_parse_message_update_returns_normalized_message():
    payload = TelegramUpdatePayload.model_validate(
        {
            "update_id": 10,
            "message": {
                "message_id": 22,
                "from": {"id": 1001, "first_name": "Alice"},
                "chat": {"id": 2002, "type": "private"},
                "text": "/start",
            },
        }
    )

    result = parse_update(payload)

    assert result is not None
    assert result.update_type == "message"
    assert result.telegram_user_id == 1001
    assert result.chat_id == 2002
    assert result.text == "/start"


def test_parse_callback_update_returns_normalized_callback():
    payload = TelegramUpdatePayload.model_validate(
        {
            "update_id": 11,
            "callback_query": {
                "id": "cb-1",
                "from": {"id": 1002, "first_name": "Bob"},
                "data": "offer_accept:123",
                "message": {
                    "message_id": 33,
                    "from": {"id": 1002, "first_name": "Bob"},
                    "chat": {"id": 2003, "type": "private"},
                    "text": "Offer",
                },
            },
        }
    )

    result = parse_update(payload)

    assert result is not None
    assert result.update_type == "callback_query"
    assert result.callback_query_id == "cb-1"
    assert result.callback_data == "offer_accept:123"
    assert result.message_id == 33


def test_parse_update_returns_none_for_unsupported_payload():
    payload = TelegramUpdatePayload.model_validate({"update_id": 12})

    assert parse_update(payload) is None
