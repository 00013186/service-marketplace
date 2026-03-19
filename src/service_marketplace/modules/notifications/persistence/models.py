from __future__ import annotations

from sqlalchemy import Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from service_marketplace.modules.notifications.domain.enums import OutboundEventStatus


_OUTBOUND_EVENT_STATUS = sa.Enum(OutboundEventStatus, name="outbound_event_status")


class OutboundEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "outbound_events"
    __table_args__ = (
        Index("ix_outbound_events_status_available_at", "status", "available_at"),
    )

    aggregate_type: Mapped[str] = mapped_column(String(120), nullable=False)
    aggregate_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    channel: Mapped[str] = mapped_column(String(64), nullable=False)
    recipient_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[OutboundEventStatus] = mapped_column(
        _OUTBOUND_EVENT_STATUS,
        nullable=False,
        server_default=sa.text("'pending'"),
    )
    attempt_count: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("0"))
    available_at: Mapped[object] = mapped_column(sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"))
    sent_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
