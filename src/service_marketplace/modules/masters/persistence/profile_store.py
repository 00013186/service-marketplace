"""Concrete master-profile persistence adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.masters.application.dto import MasterProfileSnapshot
from service_marketplace.modules.masters.domain.errors import MasterProfileNotFoundError
from service_marketplace.modules.masters.persistence.models import MasterProfile


class SqlAlchemyMasterProfileStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, uow: UnitOfWork | None, master_profile_id, *, for_update: bool = False) -> MasterProfileSnapshot | None:
        stmt = sa.select(MasterProfile).where(MasterProfile.id == master_profile_id)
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

    def save(self, uow: UnitOfWork, profile: MasterProfileSnapshot) -> None:
        session = require_session(uow)
        entity = session.get(MasterProfile, profile.id)
        if entity is None:
            raise MasterProfileNotFoundError(f"Master profile {profile.id} was not found.")
        entity.lifecycle_status = profile.lifecycle_status
        entity.availability_status = profile.availability_status
        entity.public_display_name = profile.public_display_name
        entity.reliability_score_current = profile.reliability_score_current
        entity.public_rating_avg = profile.public_rating_avg
        entity.public_rating_count = profile.public_rating_count


def _to_snapshot(entity: MasterProfile) -> MasterProfileSnapshot:
    return MasterProfileSnapshot(
        id=entity.id,
        user_id=entity.user_id,
        lifecycle_status=entity.lifecycle_status,
        availability_status=entity.availability_status,
        public_display_name=entity.public_display_name,
        reliability_score_current=entity.reliability_score_current,
        public_rating_avg=float(entity.public_rating_avg),
        public_rating_count=entity.public_rating_count,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
