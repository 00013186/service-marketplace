"""Concrete SQLAlchemy unit-of-work implementation."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.uow import UnitOfWork


class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = self._session_factory()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if exc_type is not None and self._session is not None:
                self.rollback()
        finally:
            self.close()
        return None

    @property
    def session(self) -> Session:
        if self._session is None:
            raise RuntimeError("Unit of work session is not available outside an active context.")
        return self._session

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None


class SqlAlchemyUnitOfWorkFactory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def __call__(self) -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(self._session_factory)


def require_session(uow: UnitOfWork) -> Session:
    if not isinstance(uow, SqlAlchemyUnitOfWork):
        raise TypeError("The configured unit of work must be SqlAlchemyUnitOfWork for SQLAlchemy adapters.")
    return uow.session