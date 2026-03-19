from __future__ import annotations

from sqlalchemy import ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus


_MASTER_LIFECYCLE_STATUS = sa.Enum(MasterLifecycleStatus, name="master_lifecycle_status")
_MASTER_AVAILABILITY_STATUS = sa.Enum(MasterAvailabilityStatus, name="master_availability_status")


class MasterProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "master_profiles"

    user_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)
    public_display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lifecycle_status: Mapped[MasterLifecycleStatus] = mapped_column(
        _MASTER_LIFECYCLE_STATUS,
        nullable=False,
        server_default=sa.text("'pending_application'"),
    )
    availability_status: Mapped[MasterAvailabilityStatus] = mapped_column(
        _MASTER_AVAILABILITY_STATUS,
        nullable=False,
        server_default=sa.text("'offline'"),
    )
    reliability_score_current: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("50"))
    public_rating_avg: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, server_default=sa.text("0"))
    public_rating_count: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("0"))


class MasterCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "master_categories"
    __table_args__ = (
        UniqueConstraint("master_profile_id", "service_category_id"),
    )

    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    service_category_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("service_categories.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.text("true"))


class MasterServiceArea(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "master_service_areas"
    __table_args__ = (
        UniqueConstraint("master_profile_id", "service_area_id"),
    )

    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    service_area_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("service_areas.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.text("true"))
