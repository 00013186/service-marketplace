"""Concrete reliability projection adapter."""

from __future__ import annotations

import sqlalchemy as sa

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.domain.errors import ReliabilityLedgerConflictError


class SqlAlchemyReliabilityProjectionStore:
    def __init__(self) -> None:
        self._master_profiles = Base.metadata.tables["master_profiles"]

    def update_reliability_score(self, uow: UnitOfWork, *, master_profile_id, score: int) -> None:
        session = require_session(uow)
        stmt = (
            sa.update(self._master_profiles)
            .where(self._master_profiles.c.id == master_profile_id)
            .values(reliability_score_current=score)
        )
        result = session.execute(stmt)
        if result.rowcount != 1:
            raise ReliabilityLedgerConflictError(
                f"Master profile {master_profile_id} could not be updated for reliability projection."
            )
