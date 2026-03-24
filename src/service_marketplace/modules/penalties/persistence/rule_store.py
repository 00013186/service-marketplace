"""Read-only penalties rule adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import PenaltyRuleSnapshot
from service_marketplace.modules.penalties.domain.errors import InvalidPenaltyRuleConfigError, PenaltyRuleNotFoundError
from service_marketplace.modules.penalties.persistence.models import PenaltyRule


class SqlAlchemyPenaltyRuleStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_by_code(self, uow: UnitOfWork | None, rule_code: str) -> PenaltyRuleSnapshot | None:
        stmt = sa.select(PenaltyRule).where(PenaltyRule.rule_code == rule_code)
        entity = self._scalar_one_or_none(uow, stmt)
        if entity is None:
            return None
        return _to_snapshot(entity)

    def list_active_inactivity_rules(self, uow: UnitOfWork | None) -> tuple[PenaltyRuleSnapshot, ...]:
        stmt = (
            sa.select(PenaltyRule)
            .where(PenaltyRule.is_active.is_(True), PenaltyRule.threshold_minutes.is_not(None))
            .order_by(PenaltyRule.rule_code)
        )
        entities = self._scalars_all(uow, stmt)
        return tuple(_to_snapshot(entity) for entity in entities)

    def get_single_active_inactivity_rule(self, uow: UnitOfWork | None) -> PenaltyRuleSnapshot:
        rules = self.list_active_inactivity_rules(uow)
        if not rules:
            raise PenaltyRuleNotFoundError("No active inactivity penalty rule is configured.")
        if len(rules) != 1:
            raise InvalidPenaltyRuleConfigError(
                "Exactly one active inactivity penalty rule with threshold_minutes must be configured."
            )
        return rules[0]

    def _scalar_one_or_none(self, uow: UnitOfWork | None, stmt: sa.Select):
        if uow is None:
            with self._session_factory() as session:
                return session.execute(stmt).scalar_one_or_none()
        return require_session(uow).execute(stmt).scalar_one_or_none()

    def _scalars_all(self, uow: UnitOfWork | None, stmt: sa.Select):
        if uow is None:
            with self._session_factory() as session:
                return session.execute(stmt).scalars().all()
        return require_session(uow).execute(stmt).scalars().all()


def _to_snapshot(entity: PenaltyRule) -> PenaltyRuleSnapshot:
    return PenaltyRuleSnapshot(
        id=entity.id,
        rule_code=entity.rule_code,
        is_active=entity.is_active,
        description=entity.description,
        threshold_minutes=entity.threshold_minutes,
        reliability_delta=entity.reliability_delta,
        config_json=entity.config_json,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
