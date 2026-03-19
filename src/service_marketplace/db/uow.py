"""Transaction boundary contracts for application services."""

from __future__ import annotations

from typing import Protocol, Self


class UnitOfWork(Protocol):
    def __enter__(self) -> Self:
        ...

    def __exit__(self, exc_type, exc, tb) -> bool | None:
        ...

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...


class UnitOfWorkFactory(Protocol):
    def __call__(self) -> UnitOfWork:
        ...
