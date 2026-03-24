"""Notifications domain errors."""

from __future__ import annotations

from service_marketplace.common.errors import ServiceMarketplaceError


class NotificationError(ServiceMarketplaceError):
    """Base error for outbound notification execution."""


class UnsupportedOutboundEventError(NotificationError):
    """Raised when an outbound event type cannot be rendered or delivered."""


class NotificationRecipientNotFoundError(NotificationError):
    """Raised when a transport-neutral recipient ref cannot be resolved."""


class NotificationChannelNotSupportedError(NotificationError):
    """Raised when an outbound channel is not supported in the current phase."""
