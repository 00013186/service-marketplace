"""Fulfillment action rules after assignment."""

from __future__ import annotations

from dataclasses import dataclass

from service_marketplace.modules.fulfillment.domain.enums import MeaningfulMasterAction
from service_marketplace.modules.fulfillment.domain.errors import ActionNotAllowedForOrderStateError, InvalidMasterActionError
from service_marketplace.modules.orders.public import OrderStatus


@dataclass(frozen=True, slots=True)
class FulfillmentActionEffect:
    action: MeaningfulMasterAction
    allowed_statuses: frozenset[OrderStatus]
    target_status: OrderStatus | None
    resets_inactivity_deadline: bool = True


_ACTION_EFFECTS = {
    MeaningfulMasterAction.CONTACTED_CLIENT: FulfillmentActionEffect(
        action=MeaningfulMasterAction.CONTACTED_CLIENT,
        allowed_statuses=frozenset({OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}),
        target_status=None,
    ),
    MeaningfulMasterAction.ON_THE_WAY: FulfillmentActionEffect(
        action=MeaningfulMasterAction.ON_THE_WAY,
        allowed_statuses=frozenset({OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}),
        target_status=None,
    ),
    MeaningfulMasterAction.IN_PROGRESS: FulfillmentActionEffect(
        action=MeaningfulMasterAction.IN_PROGRESS,
        allowed_statuses=frozenset({OrderStatus.ASSIGNED}),
        target_status=OrderStatus.IN_PROGRESS,
    ),
    MeaningfulMasterAction.WAITING_CLIENT_CONFIRMATION: FulfillmentActionEffect(
        action=MeaningfulMasterAction.WAITING_CLIENT_CONFIRMATION,
        allowed_statuses=frozenset({OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}),
        target_status=OrderStatus.WAITING_CLIENT_CONFIRMATION,
    ),
}


def resolve_action_effect(
    current_status: OrderStatus,
    action: MeaningfulMasterAction,
) -> FulfillmentActionEffect:
    try:
        effect = _ACTION_EFFECTS[action]
    except KeyError as exc:
        raise InvalidMasterActionError(f"Unsupported master action: {action}") from exc

    if current_status not in effect.allowed_statuses:
        raise ActionNotAllowedForOrderStateError(
            f"Action {action.value} is not allowed while order is {current_status.value}."
        )

    return effect
