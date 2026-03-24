"""Concrete penalties event store."""

from __future__ import annotations

import sqlalchemy as sa

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import PenaltyEventSnapshot
from service_marketplace.modules.penalties.domain.errors import PenaltyEventNotFoundError
from service_marketplace.modules.penalties.persistence.models import PenaltyEvent


class SqlAlchemyPenaltyEventStore:
    def add(self, uow: UnitOfWork, event: PenaltyEventSnapshot) -> None:
        session = require_session(uow)
        entity = PenaltyEvent(
            id=event.id,
            penalty_rule_id=event.penalty_rule_id,
            order_id=event.order_id,
            master_profile_id=event.master_profile_id,
            order_assignment_id=event.order_assignment_id,
            rule_code=event.rule_code,
            rule_snapshot_json=None if event.rule_snapshot_json is None else dict(event.rule_snapshot_json),
            waived_at=event.waived_at,
            waive_reason=event.waive_reason,
        )
        if event.created_at is not None:
            entity.created_at = event.created_at
        session.add(entity)

    def get(self, uow: UnitOfWork | None, penalty_event_id, *, for_update: bool = False) -> PenaltyEventSnapshot | None:
        if uow is None:
            raise TypeError("Penalty event lookups require an active SQLAlchemy unit of work.")
        stmt = sa.select(PenaltyEvent).where(PenaltyEvent.id == penalty_event_id)
        if for_update:
            stmt = stmt.with_for_update()
        entity = require_session(uow).execute(stmt).scalar_one_or_none()
        if entity is None:
            return None
        return _to_snapshot(entity)

    def find_existing(
        self,
        uow: UnitOfWork | None,
        *,
        rule_code,
        order_id,
        order_assignment_id,
    ) -> PenaltyEventSnapshot | None:
        if uow is None:
            raise TypeError("Penalty event lookups require an active SQLAlchemy unit of work.")
        session = require_session(uow)
        stmt = sa.select(PenaltyEvent).where(
            PenaltyEvent.rule_code == rule_code,
            PenaltyEvent.order_id == order_id,
        )
        if order_assignment_id is None:
            stmt = stmt.where(PenaltyEvent.order_assignment_id.is_(None))
        else:
            stmt = stmt.where(PenaltyEvent.order_assignment_id == order_assignment_id)
        entity = session.execute(stmt).scalar_one_or_none()
        if entity is None:
            return None
        return _to_snapshot(entity)

    def waive(self, uow: UnitOfWork, *, penalty_event_id, waived_at, waive_reason: str) -> PenaltyEventSnapshot:
        session = require_session(uow)
        entity = session.get(PenaltyEvent, penalty_event_id)
        if entity is None:
            raise PenaltyEventNotFoundError(f"Penalty event {penalty_event_id} was not found.")
        entity.waived_at = waived_at
        entity.waive_reason = waive_reason
        session.flush()
        return _to_snapshot(entity)


def _to_snapshot(entity: PenaltyEvent) -> PenaltyEventSnapshot:
    return PenaltyEventSnapshot(
        id=entity.id,
        penalty_rule_id=entity.penalty_rule_id,
        order_id=entity.order_id,
        master_profile_id=entity.master_profile_id,
        order_assignment_id=entity.order_assignment_id,
        rule_code=entity.rule_code,
        rule_snapshot_json=entity.rule_snapshot_json,
        created_at=entity.created_at,
        waived_at=entity.waived_at,
        waive_reason=entity.waive_reason,
    )
