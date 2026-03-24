"""Pure admin override rules for orders."""

from __future__ import annotations

from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.orders.domain.errors import InvalidAdminOrderOverrideError


_FORCE_CANCEL_ALLOWED = frozenset({
    OrderStatus.SUBMITTED,
    OrderStatus.OPEN_FOR_OFFERS,
    OrderStatus.ASSIGNED,
    OrderStatus.IN_PROGRESS,
    OrderStatus.WAITING_CLIENT_CONFIRMATION,
})

_FORCE_REOPEN_ALLOWED = frozenset({
    OrderStatus.CANCELED,
    OrderStatus.EXPIRED,
})


def assert_force_cancel_allowed(current: OrderStatus) -> None:
    if current not in _FORCE_CANCEL_ALLOWED:
        raise InvalidAdminOrderOverrideError(
            f"Order force-cancel is not allowed from status {current.value}."
        )


def assert_force_reopen_allowed(current: OrderStatus) -> None:
    if current not in _FORCE_REOPEN_ALLOWED:
        raise InvalidAdminOrderOverrideError(
            f"Order force-reopen is not allowed from status {current.value}."
        )
