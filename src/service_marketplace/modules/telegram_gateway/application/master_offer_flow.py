"""Master Telegram offer-view and acceptance flow orchestration."""

from __future__ import annotations

from uuid import UUID

from service_marketplace.common.clock import Clock
from service_marketplace.common.errors import ValidationError
from service_marketplace.modules.dispatch.application.dto import AcceptOfferCommand
from service_marketplace.modules.telegram_gateway.application.dto import GatewayResult, GatewayScreen, NormalizedTelegramUpdate, TelegramActorContext
from service_marketplace.modules.telegram_gateway.application.ports import DispatchServicePort, TelegramQueryPort


class MasterOfferFlow:
    def __init__(
        self,
        *,
        query_port: TelegramQueryPort,
        dispatch_service: DispatchServicePort,
        clock: Clock,
    ) -> None:
        self._query_port = query_port
        self._dispatch_service = dispatch_service
        self._clock = clock

    def show_offers(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
    ) -> GatewayResult:
        self._assert_master_actor(actor)
        chat_id = self._require_chat_id(update)
        offers = self._query_port.list_master_pending_offers(actor.master_profile_id)
        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="master_offer_list",
                    chat_id=chat_id,
                    message_id=update.message_id,
                    payload=offers,
                ),
            ),
        )

    def show_offer_detail(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
        offer_id: str | None,
    ) -> GatewayResult:
        self._assert_master_actor(actor)
        chat_id = self._require_chat_id(update)
        offer = self._query_port.get_master_offer(
            master_profile_id=actor.master_profile_id,
            offer_id=self._require_uuid(offer_id),
        )
        if offer is None:
            raise ValidationError("That offer is no longer available.")
        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="master_offer_detail",
                    chat_id=chat_id,
                    message_id=update.message_id,
                    payload=offer,
                ),
            ),
        )

    def accept_offer(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
        offer_id: str | None,
    ) -> GatewayResult:
        self._assert_master_actor(actor)
        chat_id = self._require_chat_id(update)
        offer = self._query_port.get_master_offer(
            master_profile_id=actor.master_profile_id,
            offer_id=self._require_uuid(offer_id),
        )
        if offer is None:
            raise ValidationError("That offer is no longer available.")

        accepted = self._dispatch_service.accept_offer(
            AcceptOfferCommand(
                order_id=offer.order_id,
                offer_id=offer.offer_id,
                master_profile_id=actor.master_profile_id,
                accepted_at=self._clock.now(),
                actor_type="master",
                actor_ref=str(actor.telegram_user_id),
            )
        )
        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="offer_accepted",
                    chat_id=chat_id,
                    message_id=update.message_id,
                    payload={
                        "offer": offer,
                        "result": accepted,
                    },
                ),
            ),
        )

    @staticmethod
    def _assert_master_actor(actor: TelegramActorContext) -> None:
        if not actor.is_master or actor.master_profile_id is None:
            raise ValidationError("Only linked master accounts can view or accept offers.")

    @staticmethod
    def _require_chat_id(update: NormalizedTelegramUpdate) -> int:
        if update.chat_id is None:
            raise ValidationError("Telegram chat context is required.")
        return update.chat_id

    @staticmethod
    def _require_uuid(value: str | None) -> UUID:
        if value is None:
            raise ValidationError("Missing offer reference.")
        try:
            return UUID(value)
        except ValueError as exc:
            raise ValidationError("Invalid offer reference.") from exc