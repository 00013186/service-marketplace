"""Concrete review-rating projection adapter."""

from __future__ import annotations

import sqlalchemy as sa

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reviews.domain.errors import ReviewModerationStateError


class SqlAlchemyRatingProjectionStore:
    def __init__(self) -> None:
        self._master_profiles = Base.metadata.tables["master_profiles"]

    def update_public_rating(
        self,
        uow: UnitOfWork,
        *,
        master_profile_id,
        approved_review_count: int,
        average_stars: float,
    ) -> None:
        session = require_session(uow)
        stmt = (
            sa.update(self._master_profiles)
            .where(self._master_profiles.c.id == master_profile_id)
            .values(
                public_rating_count=approved_review_count,
                public_rating_avg=average_stars,
            )
        )
        result = session.execute(stmt)
        if result.rowcount != 1:
            raise ReviewModerationStateError(
                f"Master profile {master_profile_id} could not be updated for review rating projection."
            )
