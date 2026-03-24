"""Concrete review-history persistence adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reviews.application.dto import ReviewHistorySnapshot
from service_marketplace.modules.reviews.domain.errors import ReviewLatestVersionMismatchError
from service_marketplace.modules.reviews.persistence.models import Review, ReviewHistory


class SqlAlchemyReviewHistoryStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def add(self, uow: UnitOfWork, review_history: ReviewHistorySnapshot) -> None:
        session = require_session(uow)
        entity = ReviewHistory(
            id=review_history.id,
            review_id=review_history.review_id,
            version_no=review_history.version_no,
            stars=review_history.stars,
            comment_text=review_history.comment_text,
            moderation_status=review_history.moderation_status,
        )
        if review_history.created_at is not None:
            entity.created_at = review_history.created_at
        session.add(entity)

    def get_latest_for_review(self, uow: UnitOfWork | None, review_id, *, for_update: bool = False) -> ReviewHistorySnapshot | None:
        stmt = (
            sa.select(ReviewHistory)
            .join(Review, Review.id == ReviewHistory.review_id)
            .where(ReviewHistory.review_id == review_id, ReviewHistory.version_no == Review.latest_version_no)
        )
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

    def list_for_master(self, uow: UnitOfWork | None, master_profile_id) -> tuple[ReviewHistorySnapshot, ...]:
        stmt = (
            sa.select(ReviewHistory)
            .join(Review, Review.id == ReviewHistory.review_id)
            .where(Review.master_profile_id == master_profile_id)
            .order_by(ReviewHistory.review_id, ReviewHistory.version_no)
        )
        if uow is None:
            with self._session_factory() as session:
                entities = session.execute(stmt).scalars().all()
        else:
            entities = require_session(uow).execute(stmt).scalars().all()
        return tuple(_to_snapshot(entity) for entity in entities)

    def save(self, uow: UnitOfWork, review_history: ReviewHistorySnapshot) -> None:
        session = require_session(uow)
        entity = session.get(ReviewHistory, review_history.id)
        if entity is None:
            raise ReviewLatestVersionMismatchError(
                f"Review history {review_history.id} was not found for moderation."
            )
        entity.stars = review_history.stars
        entity.comment_text = review_history.comment_text
        entity.moderation_status = review_history.moderation_status


def _to_snapshot(entity: ReviewHistory) -> ReviewHistorySnapshot:
    return ReviewHistorySnapshot(
        id=entity.id,
        review_id=entity.review_id,
        version_no=entity.version_no,
        stars=entity.stars,
        comment_text=entity.comment_text,
        moderation_status=entity.moderation_status,
        created_at=entity.created_at,
    )
