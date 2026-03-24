"""Processed Telegram update persistence adapter."""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.modules.telegram_gateway.persistence.models import ProcessedTelegramUpdate


class SqlAlchemyProcessedUpdateStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def has_processed(self, update_id: int) -> bool:
        stmt = sa.select(ProcessedTelegramUpdate.id).where(
            ProcessedTelegramUpdate.telegram_update_id == update_id,
        )
        with self._session_factory() as session:
            return session.execute(stmt).scalar_one_or_none() is not None

    def mark_processed(self, update_id: int, *, update_type: str, processed_at: datetime) -> None:
        with self._session_factory() as session:
            session.add(
                ProcessedTelegramUpdate(
                    telegram_update_id=update_id,
                    update_type=update_type,
                    processed_at=processed_at,
                )
            )
            try:
                session.commit()
            except IntegrityError:
                session.rollback()