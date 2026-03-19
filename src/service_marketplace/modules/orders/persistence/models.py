from __future__ import annotations

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from service_marketplace.modules.orders.domain.enums import OrderStatus


_ORDER_STATUS = sa.Enum(OrderStatus, name="order_status")


class Order(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_status", "status"),
        Index("ix_orders_next_master_action_due_at", "next_master_action_due_at"),
    )

    client_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("client_profiles.id"), nullable=False)
    service_category_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("service_categories.id"), nullable=False)
    service_area_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("service_areas.id"), nullable=False)
    assigned_master_profile_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=True)
    status: Mapped[OrderStatus] = mapped_column(_ORDER_STATUS, nullable=False, server_default=sa.text("'draft'"))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    budget_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    address_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_meaningful_master_action_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    next_master_action_due_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    completed_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    canceled_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


class OrderEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "order_events"
    __table_args__ = (
        Index("ix_order_events_order_id_created_at", "order_id", "created_at"),
    )

    order_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    actor_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
