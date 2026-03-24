"""Boundary-safe overdue inactivity target reads."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.penalties.application.dto import DueInactivityTargetSnapshot


class SqlAlchemyInactivityPenaltyTargetReader:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._orders = Base.metadata.tables["orders"]
        self._assignments = Base.metadata.tables["order_assignments"]

    def list_due_targets(
        self,
        uow: UnitOfWork | None,
        *,
        due_before,
        limit: int,
    ) -> tuple[DueInactivityTargetSnapshot, ...]:
        stmt = (
            sa.select(
                self._orders.c.id.label("order_id"),
                self._assignments.c.id.label("assignment_id"),
                self._assignments.c.master_profile_id,
                self._orders.c.next_master_action_due_at,
            )
            .select_from(
                self._orders.join(
                    self._assignments,
                    sa.and_(
                        self._assignments.c.order_id == self._orders.c.id,
                        self._assignments.c.status == "active",
                    ),
                )
            )
            .where(
                self._orders.c.status.in_(("assigned", "in_progress")),
                self._orders.c.next_master_action_due_at.is_not(None),
                self._orders.c.next_master_action_due_at <= due_before,
                self._orders.c.assigned_master_profile_id == self._assignments.c.master_profile_id,
            )
            .order_by(self._orders.c.next_master_action_due_at, self._orders.c.id)
            .limit(limit)
        )
        if uow is None:
            with self._session_factory() as session:
                rows = session.execute(stmt).mappings().all()
        else:
            rows = require_session(uow).execute(stmt).mappings().all()
        return tuple(
            DueInactivityTargetSnapshot(
                order_id=row["order_id"],
                assignment_id=row["assignment_id"],
                master_profile_id=row["master_profile_id"],
                next_master_action_due_at=row["next_master_action_due_at"],
            )
            for row in rows
        )
