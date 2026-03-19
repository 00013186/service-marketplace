"""Database engine and session-factory ownership for the Phase 2 foundation."""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.app.config import Settings, get_settings


def create_engine_from_settings(settings: Settings | None = None) -> Engine:
    resolved = settings or get_settings()
    if not resolved.database_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    return create_engine(resolved.database_url, echo=resolved.database_echo, future=True)


def create_session_factory(settings: Settings | None = None) -> sessionmaker[Session]:
    engine = create_engine_from_settings(settings)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
