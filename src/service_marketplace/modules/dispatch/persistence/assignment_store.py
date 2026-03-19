"""Concrete order-assignment persistence adapter."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.application.dto import AssignmentCreation, OrderAssignmentSnapshot
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus
from service_marketplace.modules.dispatch.domain.errors import AssignmentNotFoundError
from service_marketplace.modules.dispatch.persistence.models import OrderAssignment


class SqlAlchemyAssignmentStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_active_by_order(
        self,
        uow: UnitOfWork | None,
        order_id: UUID,
        *,
        for_update: bool = False,
    ) -> OrderAssignmentSnapshot | None:
        stmt = sa.select(OrderAssignment).where(
            OrderAssignment.order_id == order_id,
            OrderAssignment.status == OrderAssignmentStatus.ACTIVE,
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

    def get_active_by_master(
        self,
        uow: UnitOfWork | None,
        master_profile_id: UUID,
        *,
        for_update: bool = False,
    ) -> OrderAssignmentSnapshot | None:
        stmt = sa.select(OrderAssignment).where(
            OrderAssignment.master_profile_id == master_profile_id,
            OrderAssignment.status == OrderAssignmentStatus.ACTIVE,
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

    def create(self, uow: UnitOfWork, assignment: AssignmentCreation) -> OrderAssignmentSnapshot:
        session = require_session(uow)
        entity = OrderAssignment(
            order_id=assignment.order_id,
            master_profile_id=assignment.master_profile_id,
            assigned_at=assignment.assigned_at,
            status=assignment.status,
        )
        session.add(entity)
        session.flush()
        return _to_snapshot(entity)

    def revoke(
        self,
        uow: UnitOfWork,
        assignment_id: UUID,
        *,
        revoked_at: datetime,
        revoked_reason: str,
    ) -> OrderAssignmentSnapshot:
        session = require_session(uow)
        entity = session.get(OrderAssignment, assignment_id)
        if entity is None or entity.status != OrderAssignmentStatus.ACTIVE:
            raise AssignmentNotFoundError(f"Assignment not found: {assignment_id}")
        entity.status = OrderAssignmentStatus.REVOKED
        entity.closed_at = revoked_at
        entity.revoked_reason = revoked_reason
        session.flush()
        return _to_snapshot(entity)


def _to_snapshot(entity: OrderAssignment) -> OrderAssignmentSnapshot:
    return OrderAssignmentSnapshot(
        id=entity.id,
        order_id=entity.order_id,
        master_profile_id=entity.master_profile_id,
        status=entity.status,
        assigned_at=entity.assigned_at,
        closed_at=entity.closed_at,
        revoked_reason=entity.revoked_reason,
    )