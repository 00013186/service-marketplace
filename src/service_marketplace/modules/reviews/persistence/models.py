from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


_REVIEW_MODERATION_STATUS = sa.Enum(ReviewModerationStatus, name="review_moderation_status")


class Review(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reviews"

    order_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False, unique=True)
    client_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("client_profiles.id"), nullable=False)
    master_profile_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("master_profiles.id"), nullable=False)
    latest_version_no: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default=sa.text("0"))
    edit_window_ends_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


class ReviewHistory(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "review_history"
    __table_args__ = (
        UniqueConstraint("review_id", "version_no"),
        CheckConstraint("stars >= 1 AND stars <= 5", name="stars_between_1_and_5"),
        Index("ix_review_history_review_id_created_at", "review_id", "created_at"),
    )

    review_id: Mapped[str] = mapped_column(UUID(as_uuid=True), ForeignKey("reviews.id"), nullable=False)
    version_no: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    stars: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    comment_text: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    moderation_status: Mapped[ReviewModerationStatus] = mapped_column(
        _REVIEW_MODERATION_STATUS,
        nullable=False,
        server_default=sa.text("'approved'"),
    )
