"""Boundary-safe candidate reads for dispatch."""

from __future__ import annotations

from typing import Sequence
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus


class SqlAlchemyDispatchCandidateReader:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._master_profiles = Base.metadata.tables["master_profiles"]
        self._master_categories = Base.metadata.tables["master_categories"]
        self._master_service_areas = Base.metadata.tables["master_service_areas"]
        self._order_assignments = Base.metadata.tables["order_assignments"].alias("active_assignments")

    def list_candidates(
        self,
        uow: UnitOfWork | None,
        *,
        service_category_id: UUID,
        service_area_id: UUID,
        excluded_master_ids: frozenset[UUID],
    ) -> Sequence[DispatchCandidate]:
        stmt = self._build_statement(
            service_category_id=service_category_id,
            service_area_id=service_area_id,
            excluded_master_ids=excluded_master_ids,
        )

        if uow is None:
            with self._session_factory() as session:
                rows = session.execute(stmt).all()
        else:
            rows = require_session(uow).execute(stmt).all()

        return tuple(
            DispatchCandidate(
                master_profile_id=row.master_profile_id,
                service_category_id=row.service_category_id,
                service_area_id=row.service_area_id,
                lifecycle_status=_enum_value(row.lifecycle_status),
                availability_status=_enum_value(row.availability_status),
                reliability_score=int(row.reliability_score),
                has_active_order=bool(row.has_active_order),
                fairness_cursor=row.fairness_cursor,
                previously_offered=False,
            )
            for row in rows
        )

    def _build_statement(
        self,
        *,
        service_category_id: UUID,
        service_area_id: UUID,
        excluded_master_ids: frozenset[UUID],
    ) -> sa.Select:
        active_assignment_join = sa.and_(
            self._order_assignments.c.master_profile_id == self._master_profiles.c.id,
            self._order_assignments.c.status == OrderAssignmentStatus.ACTIVE.value,
        )
        stmt = (
            sa.select(
                self._master_profiles.c.id.label("master_profile_id"),
                self._master_categories.c.service_category_id,
                self._master_service_areas.c.service_area_id,
                self._master_profiles.c.lifecycle_status,
                self._master_profiles.c.availability_status,
                self._master_profiles.c.reliability_score_current.label("reliability_score"),
                sa.case((self._order_assignments.c.id.is_not(None), True), else_=False).label("has_active_order"),
                self._master_profiles.c.updated_at.label("fairness_cursor"),
            )
            .select_from(
                self._master_profiles
                .join(
                    self._master_categories,
                    sa.and_(
                        self._master_categories.c.master_profile_id == self._master_profiles.c.id,
                        self._master_categories.c.is_active.is_(True),
                    ),
                )
                .join(
                    self._master_service_areas,
                    sa.and_(
                        self._master_service_areas.c.master_profile_id == self._master_profiles.c.id,
                        self._master_service_areas.c.is_active.is_(True),
                    ),
                )
                .outerjoin(self._order_assignments, active_assignment_join)
            )
            .where(
                self._master_categories.c.service_category_id == service_category_id,
                self._master_service_areas.c.service_area_id == service_area_id,
            )
            .order_by(self._master_profiles.c.id)
        )
        if excluded_master_ids:
            stmt = stmt.where(self._master_profiles.c.id.notin_(tuple(excluded_master_ids)))
        return stmt


def _enum_value(value: object) -> str:
    return getattr(value, "value", value)