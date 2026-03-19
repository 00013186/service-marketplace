"""Boundary-safe catalog validation reads for orders."""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.common.errors import ValidationError
from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base


class SqlAlchemyCatalogValidationStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._service_categories = Base.metadata.tables["service_categories"]
        self._service_areas = Base.metadata.tables["service_areas"]

    def ensure_category_exists(self, service_category_id: UUID) -> None:
        self._ensure_exists(
            self._service_categories,
            service_category_id,
            message=f"Service category not found: {service_category_id}",
        )

    def ensure_service_area_exists(self, service_area_id: UUID) -> None:
        self._ensure_exists(
            self._service_areas,
            service_area_id,
            message=f"Service area not found: {service_area_id}",
        )

    def _ensure_exists(self, table: sa.Table, record_id: UUID, *, message: str) -> None:
        stmt = sa.select(table.c.id).where(table.c.id == record_id)
        with self._session_factory() as session:
            if session.execute(stmt).scalar_one_or_none() is None:
                raise ValidationError(message)