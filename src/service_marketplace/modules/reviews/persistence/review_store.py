"""Concrete review aggregate persistence adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reviews.application.dto import ReviewSnapshot
from service_marketplace.modules.reviews.domain.errors import ReviewNotFoundError
from service_marketplace.modules.reviews.persistence.models import Review


class SqlAlchemyReviewStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def add(self, uow: UnitOfWork, review: ReviewSnapshot) -> None:
        session = require_session(uow)
        session.add(
            Review(
                id=review.id,
                order_id=review.order_id,
                client_profile_id=review.client_profile_id,
                master_profile_id=review.master_profile_id,
                latest_version_no=review.latest_version_no,
                edit_window_ends_at=review.edit_window_ends_at,
                created_at=review.created_at,
                updated_at=review.updated_at,
            )
        )

    def get(self, uow: UnitOfWork | None, review_id, *, for_update: bool = False) -> ReviewSnapshot | None:
        stmt = sa.select(Review).where(Review.id == review_id)
        if for_update:
            stmt = stmt.with_for_update()
        if uow is None:
            with self._session_factory() as session:
                entity = session.execute(stmt).scalar_one_or_none()
        else:
            entity = require_session(uow).execute(stmt).scalar_one_or_none()
        if entity is None:
            return None
        return _to_snapshot(entity)

    def get_by_order(self, uow: UnitOfWork | None, order_id, *, for_update: bool = False) -> ReviewSnapshot | None:
        stmt = sa.select(Review).where(Review.order_id == order_id)
        if for_update:
            stmt = stmt.with_for_update()
        if uow is None:
            with self._session_factory() as session:
                entity = session.execute(stmt).scalar_one_or_none()
        else:
            entity = require_session(uow).execute(stmt).scalar_one_or_none()
        if entity is None:
            return None
        return _to_snapshot(entity)

    def save(self, uow: UnitOfWork, review: ReviewSnapshot) -> None:
        session = require_session(uow)
        entity = session.get(Review, review.id)
        if entity is None:
            raise ReviewNotFoundError(f"Review {review.id} was not found.")
        entity.latest_version_no = review.latest_version_no
        entity.edit_window_ends_at = review.edit_window_ends_at
        if review.updated_at is not None:
            entity.updated_at = review.updated_at


def _to_snapshot(entity: Review) -> ReviewSnapshot:
    return ReviewSnapshot(
        id=entity.id,
        order_id=entity.order_id,
        client_profile_id=entity.client_profile_id,
        master_profile_id=entity.master_profile_id,
        latest_version_no=entity.latest_version_no,
        edit_window_ends_at=entity.edit_window_ends_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
