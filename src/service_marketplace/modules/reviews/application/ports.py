"""Reviews application dependency ports."""

from __future__ import annotations

from typing import Any, Mapping, Protocol
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.orders.public import OrdersPublicService
from service_marketplace.modules.reviews.application.dto import (
    OutboundReviewEvent,
    ReviewHistorySnapshot,
    ReviewSnapshot,
)


class ReviewStorePort(Protocol):
    def add(self, uow: UnitOfWork, review: ReviewSnapshot) -> None:
        ...

    def get(self, uow: UnitOfWork | None, review_id: UUID, *, for_update: bool = False) -> ReviewSnapshot | None:
        ...

    def get_by_order(self, uow: UnitOfWork | None, order_id: UUID, *, for_update: bool = False) -> ReviewSnapshot | None:
        ...

    def save(self, uow: UnitOfWork, review: ReviewSnapshot) -> None:
        ...


class ReviewHistoryStorePort(Protocol):
    def add(self, uow: UnitOfWork, review_history: ReviewHistorySnapshot) -> None:
        ...

    def get_latest_for_review(
        self,
        uow: UnitOfWork | None,
        review_id: UUID,
        *,
        for_update: bool = False,
    ) -> ReviewHistorySnapshot | None:
        ...

    def list_for_master(self, uow: UnitOfWork | None, master_profile_id: UUID) -> tuple[ReviewHistorySnapshot, ...]:
        ...

    def save(self, uow: UnitOfWork, review_history: ReviewHistorySnapshot) -> None:
        ...


class RatingProjectionPort(Protocol):
    def update_public_rating(
        self,
        uow: UnitOfWork,
        *,
        master_profile_id: UUID,
        approved_review_count: int,
        average_stars: float,
    ) -> None:
        ...


class AuditPort(Protocol):
    def write(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_type: str,
        aggregate_id: UUID,
        actor_type: str | None,
        actor_ref: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> None:
        ...


class OutboundEventPort(Protocol):
    def enqueue(self, uow: UnitOfWork, event: OutboundReviewEvent) -> None:
        ...


class OrdersServicePort(OrdersPublicService, Protocol):
    pass


class ReviewsUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass
