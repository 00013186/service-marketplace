from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ServiceCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_categories"

    parent_id: Mapped[str | None] = mapped_column(ForeignKey("service_categories.id"), nullable=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.text("true"))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=sa.text("0"))


class ServiceArea(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "service_areas"

    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    city_name: Mapped[str] = mapped_column(String(255), nullable=False)
    district_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, server_default=sa.text("true"))
