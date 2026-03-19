from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin


class PenaltyRule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "penalty_rules"

    rule_code: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.text("true"))
    threshold_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reliability_delta: Mapped[int | None] = mapped_column(Integer, nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class PenaltyEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "penalty_events"
    __table_args__ = (
        Index("ix_penalty_events_master_profile_id_created_at", "master_profile_id", "created_at"),
    )

    penalty_rule_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), ForeignKey("penalty_rules.id"), nullable=True)
    order_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    order_assignment_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), ForeignKey("order_assignments.id"), nullable=True)
    rule_code: Mapped[str] = mapped_column(String(120), nullable=False)
    rule_snapshot_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    waived_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    waive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
