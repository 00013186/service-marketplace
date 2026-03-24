"""Concrete reliability policy settings reader."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.domain.score_policy import ReliabilityPolicySettings


class SqlAlchemyReliabilitySettingsReader:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._system_settings = Base.metadata.tables["system_settings"]

    def get_policy_settings(self, uow: UnitOfWork | None = None) -> ReliabilityPolicySettings:
        stmt = sa.select(self._system_settings.c.value_json).where(self._system_settings.c.key == "reliability_policy")
        if uow is None:
            with self._session_factory() as session:
                payload = session.execute(stmt).scalar_one_or_none()
        else:
            payload = require_session(uow).execute(stmt).scalar_one_or_none()
        data = dict(payload or {})
        defaults = ReliabilityPolicySettings()
        return ReliabilityPolicySettings(
            baseline_score=int(data.get("baseline_score", defaults.baseline_score)),
            min_score=int(data.get("min_score", defaults.min_score)),
            max_score=int(data.get("max_score", defaults.max_score)),
        )
