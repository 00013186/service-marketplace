from __future__ import annotations

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column
import sqlalchemy as sa

from service_marketplace.db.base import Base
from service_marketplace.db.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin


class ProcessedTelegramUpdate(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "processed_telegram_updates"

    telegram_update_id: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True)
    update_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    processed_at: Mapped[object | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
