"""Client Telegram order-creation flow orchestration."""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from uuid import UUID

from service_marketplace.common.clock import Clock
from service_marketplace.common.errors import StateConflictError, ValidationError
from service_marketplace.modules.dispatch.application.dto import DispatchBatchCommand
from service_marketplace.modules.orders.application.dto import CreateOrderCommand, OpenOrderForOffersCommand
from service_marketplace.modules.telegram_gateway.application.dto import (
    GatewayResult,
    GatewayScreen,
    NormalizedTelegramUpdate,
    OrderCreationDraft,
    TelegramActorContext,
)
from service_marketplace.modules.telegram_gateway.application.ports import DispatchServicePort, OrdersServicePort, TelegramQueryPort


_STEP_CATEGORY = "awaiting_category"
_STEP_SERVICE_AREA = "awaiting_service_area"
_STEP_DESCRIPTION = "awaiting_description"
_STEP_BUDGET = "awaiting_budget"
_STEP_ADDRESS = "awaiting_address"
_STEP_CONFIRM = "awaiting_confirm"


class OrderCreationFlow:
    def __init__(
        self,
        *,
        query_port: TelegramQueryPort,
        orders_service: OrdersServicePort,
        dispatch_service: DispatchServicePort,
        clock: Clock,
    ) -> None:
        self._query_port = query_port
        self._orders_service = orders_service
        self._dispatch_service = dispatch_service
        self._clock = clock

    def start(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
    ) -> GatewayResult:
        self._assert_client_actor(actor)
        chat_id = self._require_chat_id(update)
        categories = self._query_port.list_service_categories()
        if not categories:
            raise ValidationError("No service categories are available right now.")
        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="order_select_category",
                    chat_id=chat_id,
                    message_id=update.message_id,
                    payload=categories,
                ),
            ),
            draft_to_save=OrderCreationDraft(step=_STEP_CATEGORY),
        )

    def handle_text(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
        draft: OrderCreationDraft | None,
    ) -> GatewayResult:
        self._assert_client_actor(actor)
        chat_id = self._require_chat_id(update)
        if draft is None:
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="empty_state",
                        chat_id=chat_id,
                        message_id=update.message_id,
                        payload={
                            "title": "No active order draft",
                            "message": "Use /new_order to start a new order request.",
                        },
                    ),
                ),
            )

        text = (update.text or "").strip()
        if draft.step == _STEP_DESCRIPTION:
            if not text:
                raise ValidationError("Send a short order description.")
            updated_draft = replace(draft, step=_STEP_BUDGET, description=text)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_enter_budget",
                        chat_id=chat_id,
                        message_id=update.message_id,
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if draft.step == _STEP_BUDGET:
            updated_draft = replace(draft, step=_STEP_ADDRESS, budget_note=text or None)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_enter_address",
                        chat_id=chat_id,
                        message_id=update.message_id,
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if draft.step == _STEP_ADDRESS:
            updated_draft = replace(draft, step=_STEP_CONFIRM, address_text=text or None)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_confirm",
                        chat_id=chat_id,
                        message_id=update.message_id,
                        payload=self._build_confirmation_payload(updated_draft),
                    ),
                ),
                draft_to_save=updated_draft,
            )

        return GatewayResult(
            screens=(
                GatewayScreen(
                    kind="empty_state",
                    chat_id=chat_id,
                    message_id=update.message_id,
                    payload={
                        "title": "Use the buttons below",
                        "message": "Finish the current order step with the Telegram buttons or start a new draft with /new_order.",
                    },
                ),
            ),
        )

    def handle_callback(
        self,
        *,
        update: NormalizedTelegramUpdate,
        actor: TelegramActorContext,
        draft: OrderCreationDraft | None,
        action: str,
        reference_id: str | None,
    ) -> GatewayResult:
        self._assert_client_actor(actor)
        chat_id = self._require_chat_id(update)

        if action == "order_category":
            category_id = self._require_uuid(reference_id, "service category")
            category = self._query_port.get_service_category(category_id)
            if category is None:
                raise ValidationError("The selected service category is no longer available.")
            updated_draft = OrderCreationDraft(step=_STEP_SERVICE_AREA, service_category_id=category.id)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_select_area",
                        chat_id=chat_id,
                        message_id=update.message_id,
                        payload=self._query_port.list_service_areas(),
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if draft is None:
            raise ValidationError("Start a new order draft with /new_order first.")

        if action == "order_area":
            area_id = self._require_uuid(reference_id, "service area")
            area = self._query_port.get_service_area(area_id)
            if area is None:
                raise ValidationError("The selected service area is no longer available.")
            updated_draft = replace(draft, step=_STEP_DESCRIPTION, service_area_id=area.id)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_enter_description",
                        chat_id=chat_id,
                        message_id=update.message_id,
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if action == "order_budget_skip":
            updated_draft = replace(draft, step=_STEP_ADDRESS, budget_note=None)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_enter_address",
                        chat_id=chat_id,
                        message_id=update.message_id,
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if action == "order_address_skip":
            updated_draft = replace(draft, step=_STEP_CONFIRM, address_text=None)
            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_confirm",
                        chat_id=chat_id,
                        message_id=update.message_id,
                        payload=self._build_confirmation_payload(updated_draft),
                    ),
                ),
                draft_to_save=updated_draft,
            )

        if action == "order_confirm":
            if draft.service_category_id is None or draft.service_area_id is None or not draft.description:
                raise ValidationError("The order draft is incomplete.")

            order = self._orders_service.create_order(
                CreateOrderCommand(
                    client_profile_id=actor.client_profile_id,
                    service_category_id=draft.service_category_id,
                    service_area_id=draft.service_area_id,
                    description=draft.description,
                    budget_note=draft.budget_note,
                    address_text=draft.address_text,
                    actor_type="client",
                    actor_ref=str(actor.telegram_user_id),
                )
            )
            order = self._orders_service.open_for_offers(
                OpenOrderForOffersCommand(
                    order_id=order.id,
                    actor_type="system",
                    actor_ref="telegram_gateway",
                )
            )

            dispatch_result = None
            try:
                dispatch_result = self._dispatch_service.dispatch_initial_batch(
                    DispatchBatchCommand(
                        order_id=order.id,
                        actor_type="system",
                        actor_ref="telegram_gateway",
                    )
                )
            except StateConflictError:
                dispatch_result = None

            return GatewayResult(
                screens=(
                    GatewayScreen(
                        kind="order_submitted",
                        chat_id=chat_id,
                        message_id=update.message_id,
                        payload={
                            "order": order,
                            "category": self._query_port.get_service_category(draft.service_category_id),
                            "service_area": self._query_port.get_service_area(draft.service_area_id),
                            "dispatched_count": len(dispatch_result.offers) if dispatch_result is not None else 0,
                        },
                    ),
                ),
                clear_order_creation_draft=True,
            )

        raise ValidationError("Unsupported order action.")

    def _build_confirmation_payload(self, draft: OrderCreationDraft) -> dict[str, Any]:
        if draft.service_category_id is None or draft.service_area_id is None or not draft.description:
            raise ValidationError("The order draft is incomplete.")
        category = self._query_port.get_service_category(draft.service_category_id)
        area = self._query_port.get_service_area(draft.service_area_id)
        if category is None or area is None:
            raise ValidationError("The selected category or service area is no longer available.")
        return {
            "draft": draft,
            "category": category,
            "service_area": area,
        }

    @staticmethod
    def _assert_client_actor(actor: TelegramActorContext) -> None:
        if not actor.is_client or actor.client_profile_id is None:
            raise ValidationError("Only linked client accounts can create orders.")

    @staticmethod
    def _require_chat_id(update: NormalizedTelegramUpdate) -> int:
        if update.chat_id is None:
            raise ValidationError("Telegram chat context is required.")
        return update.chat_id

    @staticmethod
    def _require_uuid(value: str | None, label: str) -> UUID:
        if value is None:
            raise ValidationError(f"Missing {label} reference.")
        try:
            return UUID(value)
        except ValueError as exc:
            raise ValidationError(f"Invalid {label} reference.") from exc