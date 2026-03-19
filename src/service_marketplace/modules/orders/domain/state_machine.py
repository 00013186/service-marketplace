"""Canonical order status transition rules."""

from __future__ import annotations

from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.orders.domain.errors import InvalidOrderTransitionError


ORDER_TERMINAL_STATUSES = frozenset({
    OrderStatus.COMPLETED,
    OrderStatus.CANCELED,
    OrderStatus.EXPIRED,
})

ALLOWED_ORDER_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.DRAFT: frozenset({OrderStatus.SUBMITTED}),
    OrderStatus.SUBMITTED: frozenset({OrderStatus.OPEN_FOR_OFFERS}),
    OrderStatus.OPEN_FOR_OFFERS: frozenset({OrderStatus.ASSIGNED, OrderStatus.EXPIRED}),
    OrderStatus.ASSIGNED: frozenset({
        OrderStatus.IN_PROGRESS,
        OrderStatus.WAITING_CLIENT_CONFIRMATION,
        OrderStatus.OPEN_FOR_OFFERS,
        OrderStatus.CANCELED,
    }),
    OrderStatus.IN_PROGRESS: frozenset({
        OrderStatus.WAITING_CLIENT_CONFIRMATION,
        OrderStatus.OPEN_FOR_OFFERS,
        OrderStatus.CANCELED,
    }),
    OrderStatus.WAITING_CLIENT_CONFIRMATION: frozenset({
        OrderStatus.COMPLETED,
        OrderStatus.IN_PROGRESS,
        OrderStatus.CANCELED,
    }),
    OrderStatus.COMPLETED: frozenset(),
    OrderStatus.CANCELED: frozenset(),
    OrderStatus.EXPIRED: frozenset(),
}


def is_terminal(status: OrderStatus) -> bool:
    return status in ORDER_TERMINAL_STATUSES


def can_transition(current: OrderStatus, target: OrderStatus) -> bool:
    return target in ALLOWED_ORDER_TRANSITIONS[current]


def assert_transition_allowed(current: OrderStatus, target: OrderStatus) -> None:
    if not can_transition(current, target):
        raise InvalidOrderTransitionError(
            f"Order transition is not allowed: {current.value} -> {target.value}."
        )
