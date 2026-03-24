"""Read-only dispatch offer-expiry policy adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.domain.errors import DispatchPolicyNotFoundError
from service_marketplace.modules.dispatch.domain.offer_expiry_policy import calculate_offer_expires_at


class SqlAlchemyOfferExpiryPolicyReader:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._system_settings = Base.metadata.tables["system_settings"]

    def resolve_offer_expires_at(
        self,
        *,
        offered_at,
        uow: UnitOfWork | None = None,
    ):
        timeout_minutes = self._load_timeout_minutes(uow)
        return calculate_offer_expires_at(offered_at=offered_at, timeout_minutes=timeout_minutes)

    def _load_timeout_minutes(self, uow: UnitOfWork | None) -> int:
        stmt = sa.select(self._system_settings.c.value_json).where(
            self._system_settings.c.key == "dispatch_offer_expiry_policy"
        )
        if uow is None:
            with self._session_factory() as session:
                payload = session.execute(stmt).scalar_one_or_none()
        else:
            payload = require_session(uow).execute(stmt).scalar_one_or_none()
        if payload is None or "timeout_minutes" not in payload:
            raise DispatchPolicyNotFoundError("dispatch_offer_expiry_policy.timeout_minutes is not configured.")
        return int(payload["timeout_minutes"])
