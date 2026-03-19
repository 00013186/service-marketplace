"""Shared application and domain error types."""

from __future__ import annotations


class ServiceMarketplaceError(Exception):
    """Base error for the service marketplace backend."""


class DomainError(ServiceMarketplaceError):
    """Base error for domain-rule violations."""


class ApplicationError(ServiceMarketplaceError):
    """Base error for application-service failures."""


class NotFoundError(DomainError):
    """Raised when a requested aggregate or record cannot be found."""


class ValidationError(DomainError):
    """Raised when input data violates a domain constraint."""


class StateConflictError(DomainError):
    """Raised when an aggregate cannot change state as requested."""


class ConcurrencyConflictError(ApplicationError):
    """Raised when concurrent work invalidates an operation contract."""
