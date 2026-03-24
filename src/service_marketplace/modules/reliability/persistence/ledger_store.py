"""Concrete reliability ledger store."""

from __future__ import annotations

import sqlalchemy as sa

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reliability.application.dto import ReliabilityLedgerEntrySnapshot
from service_marketplace.modules.reliability.persistence.models import ReliabilityScoreLedger


class SqlAlchemyReliabilityLedgerStore:
    def add(self, uow: UnitOfWork, entry: ReliabilityLedgerEntrySnapshot) -> None:
        session = require_session(uow)
        entity = ReliabilityScoreLedger(
            id=entry.id,
            master_profile_id=entry.master_profile_id,
            source_type=entry.source_type,
            source_id=entry.source_id,
            delta=entry.delta,
            note=entry.note,
        )
        if entry.created_at is not None:
            entity.created_at = entry.created_at
        session.add(entity)

    def list_for_master(self, uow: UnitOfWork | None, master_profile_id) -> tuple[ReliabilityLedgerEntrySnapshot, ...]:
        if uow is None:
            raise TypeError("Reliability ledger reads require an active SQLAlchemy unit of work.")
        session = require_session(uow)
        stmt = (
            sa.select(ReliabilityScoreLedger)
            .where(ReliabilityScoreLedger.master_profile_id == master_profile_id)
            .order_by(ReliabilityScoreLedger.created_at, ReliabilityScoreLedger.id)
        )
        rows = session.execute(stmt).scalars().all()
        return tuple(
            ReliabilityLedgerEntrySnapshot(
                id=row.id,
                master_profile_id=row.master_profile_id,
                source_type=row.source_type,
                source_id=row.source_id,
                delta=row.delta,
                note=row.note,
                created_at=row.created_at,
            )
            for row in rows
        )
