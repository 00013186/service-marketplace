from __future__ import annotations

from dataclasses import dataclass

from service_marketplace.modules.telegram_gateway.transport.callback_data import OFFER_ACCEPT, encode_callback
from service_marketplace.modules.telegram_gateway.transport.router import TelegramTransportRouter
from service_marketplace.modules.telegram_gateway.transport.schemas import TelegramCallbackInstruction, TelegramMessageInstruction, TelegramResponsePlan
from tests.support.builders import build_normalized_update


@dataclass
class StubClientHandlers:
    calls: list[str]

    def handle_start(self, update):
        self.calls.append("start")
        return TelegramResponsePlan(messages=(TelegramMessageInstruction(chat_id=update.chat_id, text="start"),))

    def handle_new_order(self, update):
        self.calls.append("new_order")
        return TelegramResponsePlan(messages=(TelegramMessageInstruction(chat_id=update.chat_id, text="new_order"),))

    def handle_status(self, update):
        self.calls.append("status")
        return TelegramResponsePlan(messages=(TelegramMessageInstruction(chat_id=update.chat_id, text="status"),))

    def handle_text(self, update):
        self.calls.append("text")
        return TelegramResponsePlan(messages=(TelegramMessageInstruction(chat_id=update.chat_id, text="text"),))

    def handle_order_callback(self, update, decoded):
        self.calls.append(decoded.prefix)
        return TelegramResponsePlan(callback=TelegramCallbackInstruction(callback_query_id=update.callback_query_id, text="client"))


@dataclass
class StubMasterHandlers:
    calls: list[str]

    def handle_offers(self, update):
        self.calls.append("offers")
        return TelegramResponsePlan(messages=(TelegramMessageInstruction(chat_id=update.chat_id, text="offers"),))

    def handle_offer_callback(self, update, decoded):
        self.calls.append(decoded.prefix)
        return TelegramResponsePlan(callback=TelegramCallbackInstruction(callback_query_id=update.callback_query_id, text="master"))


def test_router_routes_start_command_to_client_handler():
    client = StubClientHandlers(calls=[])
    master = StubMasterHandlers(calls=[])
    router = TelegramTransportRouter(client_handlers=client, master_handlers=master)

    result = router.dispatch(build_normalized_update(text="/start"))

    assert client.calls == ["start"]
    assert result.messages[0].text == "start"
    assert master.calls == []


def test_router_routes_offer_callback_to_master_handler():
    client = StubClientHandlers(calls=[])
    master = StubMasterHandlers(calls=[])
    router = TelegramTransportRouter(client_handlers=client, master_handlers=master)
    update = build_normalized_update(
        update_type="callback_query",
        text=None,
        callback_query_id="cb-1",
        callback_data=encode_callback(OFFER_ACCEPT, __import__("uuid").uuid4()),
    )

    result = router.dispatch(update)

    assert master.calls == [OFFER_ACCEPT]
    assert result.callback is not None
    assert result.callback.text == "master"
    assert client.calls == []


def test_router_returns_alert_for_unsupported_callback():
    client = StubClientHandlers(calls=[])
    master = StubMasterHandlers(calls=[])
    router = TelegramTransportRouter(client_handlers=client, master_handlers=master)
    update = build_normalized_update(
        update_type="callback_query",
        text=None,
        callback_query_id="cb-2",
        callback_data="unknown:1",
    )

    result = router.dispatch(update)

    assert result.callback == TelegramCallbackInstruction(
        callback_query_id="cb-2",
        text="Unsupported action.",
        show_alert=True,
    )
    assert client.calls == []
    assert master.calls == []
