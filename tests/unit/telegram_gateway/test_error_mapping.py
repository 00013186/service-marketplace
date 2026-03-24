from __future__ import annotations

from service_marketplace.common.errors import ConcurrencyConflictError, ValidationError
from service_marketplace.modules.telegram_gateway.transport.error_mapping import build_error_response_plan
from tests.support.builders import build_normalized_update


def test_validation_error_maps_to_specific_message_and_callback_text():
    update = build_normalized_update(update_type="callback_query", text=None, callback_query_id="cb-1", callback_data="x")

    result = build_error_response_plan(update, ValidationError("Bad input"), default_parse_mode="HTML")

    assert result.messages[0].text == "Bad input"
    assert result.messages[0].parse_mode == "HTML"
    assert result.callback is not None
    assert result.callback.text == "Bad input"
    assert result.callback.show_alert is True


def test_unexpected_error_maps_to_generic_transport_message():
    update = build_normalized_update(text="/status")

    result = build_error_response_plan(update, RuntimeError("boom"), default_parse_mode=None)

    assert result.messages[0].text == "Unexpected error while handling the Telegram update."
    assert result.callback is None


def test_concurrency_conflict_uses_short_callback_text():
    update = build_normalized_update(update_type="callback_query", text=None, callback_query_id="cb-2", callback_data="x")

    result = build_error_response_plan(update, ConcurrencyConflictError("conflict"), default_parse_mode=None)

    assert result.callback is not None
    assert result.callback.text == "Already handled."
    assert result.messages[0].text == "This action was already handled elsewhere. Refresh and try again."
