from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin


class ReliabilityScoreLedger(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "reliability_score_ledger"
    __table_args__ = (
        Index("ix_reliability_score_ledger_master_profile_id_created_at", "master_profile_id", "created_at"),
    )

    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(120), nullable=False)
    source_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReliabilitySnapshot(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "reliability_snapshots"
    __table_args__ = (
        Index("ix_reliability_snapshots_master_profile_id_created_at", "master_profile_id", "created_at"),
    )

    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
