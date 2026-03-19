from __future__ import annotations

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus


_ORDER_OFFER_STATUS = sa.Enum(OrderOfferStatus, name="order_offer_status")
_ORDER_ASSIGNMENT_STATUS = sa.Enum(OrderAssignmentStatus, name="order_assignment_status")


class OrderOffer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "order_offers"
    __table_args__ = (
        UniqueConstraint("order_id", "master_profile_id"),
        Index("ix_order_offers_status_expires_at", "status", "expires_at"),
    )

    order_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    dispatch_batch_no: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("1"))
    status: Mapped[OrderOfferStatus] = mapped_column(_ORDER_OFFER_STATUS, nullable=False, server_default=sa.text("'pending'"))
    offered_at: Mapped[object] = mapped_column(sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"))
    expires_at: Mapped[object] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    responded_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


class OrderAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "order_assignments"

    order_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    status: Mapped[OrderAssignmentStatus] = mapped_column(
        _ORDER_ASSIGNMENT_STATUS,
        nullable=False,
        server_default=sa.text("'active'"),
    )
    assigned_at: Mapped[object] = mapped_column(sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"))
    closed_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)


Index(
    "uq_order_assignments_active_order",
    OrderAssignment.order_id,
    unique=True,
    postgresql_where=sa.text("status = 'active'"),
)

Index(
    "uq_order_assignments_active_master",
    OrderAssignment.master_profile_id,
    unique=True,
    postgresql_where=sa.text("status = 'active'"),
)
