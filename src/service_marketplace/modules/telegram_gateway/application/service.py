"""Telegram gateway application orchestration."""

from __future__ import annotations

from dataclasses import replace
from typing import Callable

from service_marketplace.common.clock import Clock
from service_marketplace.common.errors import ValidationError
from service_marketplace.modules.telegram_gateway.application.dto import (
    CallbackNotice,
    GatewayResult,
    GatewayScreen,
    NormalizedTelegramUpdate,
    OrderCreationDraft,
    TelegramActorContext,
)
from service_marketplace.modules.telegram_gateway.application.master_offer_flow import MasterOfferFlow
from service_marketplace.modules.telegram_gateway.application.order_creation_flow import OrderCreationFlow
from service_marketplace.modules.telegram_gateway.application.ports import (
    ConversationStateStorePort,
    ProcessedUpdateStorePort,
    TelegramQueryPort,
)
from service_marketplace.modules.telegram_gateway.application.status_flow import StatusFlow


class TelegramGatewayService:
    def __init__(
        self,
        *,
        processed_update_store: ProcessedUpdateStorePort,
        conversation_state_store: ConversationStateStorePort,
        query_port: TelegramQueryPort,
        order_creation_flow: OrderCreationFlow,
        master_offer_flow: MasterOfferFlow,
        status_flow: StatusFlow,
        clock: Clock,
        conversation_ttl_seconds: int,
    ) -> None:
        self._processed_update_store = processed_update_store
        self._conversation_state_store = conversation_state_store
        self._query_port = query_port
        self._order_creation_flow = order_creation_flow
        self._master_offer_flow = master_offer_flow
        self._status_flow = status_flow
        self._clock = clock
        self._conversation_ttl_seconds = conversation_ttl_seconds

    def handle_start(self, update: NormalizedTelegramUpdate) -> GatewayResult:
        return self._handle(update, self._build_start_menu)

    def handle_new_order(self, update: NormalizedTelegramUpdate) -> GatewayResult:
        return self._handle(
            update,
            lambda actor, draft: self._order_creation_flow.start(update=update, actor=actor),
        )

    def handle_client_text(self, update: NormalizedTelegramUpdate) -> GatewayResult:
        return self._handle(
            update,
            lambda actor, draft: self._order_creation_flow.handle_text(update=update, actor=actor, draft=draft),
        )

    def handle_order_callback(
        self,
        update: NormalizedTelegramUpdate,
        *,
        action: str,
        reference_id: str | None,
    ) -> GatewayResult:
        return self._handle(
            update,
            lambda actor, draft: self._order_creation_flow.handle_callback(
                update=update,
                actor=actor,
                draft=draft,
                action=action,
                reference_id=reference_id,
            ),
        )

    def handle_client_status(self, update: NormalizedTelegramUpdate) -> GatewayResult:
        return self._handle(
            update,
            lambda actor, draft: self._status_flow.show_client_status(update=update, actor=actor),
        )

    def handle_master_offers(self, update: NormalizedTelegramUpdate) -> GatewayResult:
        return self._handle(
            update,
            lambda actor, draft: self._master_offer_flow.show_offers(update=update, actor=actor),
        )

    def handle_master_offer_callback(
        self,
        update: NormalizedTelegramUpdate,
        *,
        action: str,
        reference_id: str | None,
    ) -> GatewayResult:
        if action == "offer_view":
            return self._handle(
                update,
                lambda actor, draft: self._master_offer_flow.show_offer_detail(
                    update=update,
                    actor=actor,
                    offer_id=reference_id,
                ),
            )
        if action == "offer_accept":
            return self._handle(
                update,
                lambda actor, draft: self._master_offer_flow.accept_offer(
                    update=update,
                    actor=actor,
                    offer_id=reference_id,
                ),
            )
        raise ValidationError("Unsupported master offer action.")

    def mark_processed(self, update: NormalizedTelegramUpdate) -> None:
        self._processed_update_store.mark_processed(
            update.update_id,
            update_type=update.update_type,
            processed_at=self._clock.now(),
        )

    def _handle(
        self,
        update: NormalizedTelegramUpdate,
        action: Callable[[TelegramActorContext, OrderCreationDraft | None], GatewayResult],
    ) -> GatewayResult:
        if self._processed_update_store.has_processed(update.update_id):
            return GatewayResult(
                callback_notice=self._build_empty_callback_notice(update),
                ignore_update=True,
            )

        actor = self._query_port.resolve_actor(
            telegram_user_id=update.telegram_user_id,
            chat_id=update.chat_id,
        )
        if actor is None:
            raise ValidationError("Telegram account is not linked to a marketplace user.")

        draft = self._load_draft(update)
        result = action(actor, draft)
        result = self._apply_draft_mutation(update, result)
        result = self._ensure_callback_notice(update, result)
        return result

    def _build_start_menu(
        self,
        actor: TelegramActorContext,
        draft: OrderCreationDraft | None,
    ) -> GatewayResult:
        if actor.chat_id is None:
            raise ValidationError("Telegram chat context is required.")
        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="start_menu",
                    chat_id=actor.chat_id,
                    payload={
                        "is_client": actor.is_client,
                        "is_master": actor.is_master,
                        "has_order_creation_draft": draft is not None,
                    },
                ),
            ),
        )

    def _load_draft(self, update: NormalizedTelegramUpdate) -> OrderCreationDraft | None:
        if update.chat_id is None:
            return None
        return self._conversation_state_store.load_order_creation_draft(update.chat_id)

    def _apply_draft_mutation(
        self,
        update: NormalizedTelegramUpdate,
        result: GatewayResult,
    ) -> GatewayResult:
        if update.chat_id is None:
            return result
        if result.clear_order_creation_draft:
            self._conversation_state_store.clear_order_creation_draft(update.chat_id)
            return result
        if result.draft_to_save is not None:
            self._conversation_state_store.save_order_creation_draft(
                update.chat_id,
                result.draft_to_save,
                ttl_seconds=self._conversation_ttl_seconds,
            )
        return result

    def _ensure_callback_notice(
        self,
        update: NormalizedTelegramUpdate,
        result: GatewayResult,
    ) -> GatewayResult:
        if update.callback_query_id is None or result.callback_notice is not None:
            return result
        return replace(
            result,
            callback_notice=CallbackNotice(callback_query_id=update.callback_query_id),
        )

    @staticmethod
    def _build_empty_callback_notice(update: NormalizedTelegramUpdate) -> CallbackNotice | None:
        if update.callback_query_id is None:
            return None
        return CallbackNotice(callback_query_id=update.callback_query_id)