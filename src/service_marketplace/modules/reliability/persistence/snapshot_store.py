"""Concrete reliability snapshot store."""

from __future__ import annotations

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.application.dto import ReliabilityScoreSnapshot
from service_marketplace.modules.reliability.persistence.models import ReliabilitySnapshot


class SqlAlchemyReliabilitySnapshotStore:
    def add(self, uow: UnitOfWork, snapshot: ReliabilityScoreSnapshot) -> None:
        session = require_session(uow)
        entity = ReliabilitySnapshot(
            id=snapshot.id,
            master_profile_id=snapshot.master_profile_id,
            score=snapshot.score,
        )
        entity.created_at = snapshot.captured_at
        session.add(entity)
