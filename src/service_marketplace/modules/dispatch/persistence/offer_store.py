"""Concrete order-offer persistence adapter."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.dispatch.application.dto import DueOfferBatchSnapshot, OfferCreation, OrderOfferSnapshot
from service_marketplace.modules.dispatch.domain.enums import OrderOfferStatus
from service_marketplace.modules.dispatch.domain.errors import OfferNotAvailableError
from service_marketplace.modules.dispatch.persistence.models import OrderOffer


class SqlAlchemyOfferStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._order_offers = Base.metadata.tables["order_offers"]

    def list_master_ids_for_order(self, uow: UnitOfWork | None, order_id: UUID) -> frozenset[UUID]:
        stmt = sa.select(OrderOffer.master_profile_id).where(OrderOffer.order_id == order_id)
        if uow is None:
            with self._session_factory() as session:
                master_ids = session.execute(stmt).scalars().all()
        else:
            master_ids = require_session(uow).execute(stmt).scalars().all()
        return frozenset(master_ids)

    def next_batch_no(self, uow: UnitOfWork, order_id: UUID) -> int:
        session = require_session(uow)
        stmt = sa.select(sa.func.max(OrderOffer.dispatch_batch_no)).where(OrderOffer.order_id == order_id)
        current = session.execute(stmt).scalar_one()
        return 1 if current is None else int(current) + 1

    def create_offers(
        self,
        uow: UnitOfWork,
        offers: tuple[OfferCreation, ...] | list[OfferCreation],
    ) -> tuple[OrderOfferSnapshot, ...]:
        session = require_session(uow)
        entities = [
            OrderOffer(
                order_id=offer.order_id,
                master_profile_id=offer.master_profile_id,
                dispatch_batch_no=offer.dispatch_batch_no,
                status=offer.status,
                offered_at=offer.offered_at,
                expires_at=offer.expires_at,
            )
            for offer in offers
        ]
        session.add_all(entities)
        session.flush()
        return tuple(_to_snapshot(entity) for entity in entities)

    def get(self, uow: UnitOfWork | None, offer_id: UUID, *, for_update: bool = False) -> OrderOfferSnapshot | None:
        stmt = sa.select(OrderOffer).where(OrderOffer.id == offer_id)
        if for_update:
            stmt = stmt.with_for_update()

        if uow is None:
            with self._session_factory() as session:
                entity = session.execute(stmt).scalar_one_or_none()
        else:
            entity = require_session(uow).execute(stmt).scalar_one_or_none()

        if entity is None:
            return None
        return _to_snapshot(entity)

    def mark_accepted(self, uow: UnitOfWork, offer_id: UUID, *, responded_at: datetime) -> OrderOfferSnapshot:
        session = require_session(uow)
        entity = session.get(OrderOffer, offer_id)
        if entity is None:
            raise OfferNotAvailableError(f"Offer not available: {offer_id}")
        entity.status = OrderOfferStatus.ACCEPTED
        entity.responded_at = responded_at
        session.flush()
        return _to_snapshot(entity)

    def close_other_open_offers(
        self,
        uow: UnitOfWork,
        *,
        order_id: UUID,
        winner_offer_id: UUID,
        closed_at: datetime,
        closed_status: OrderOfferStatus,
    ) -> None:
        session = require_session(uow)
        stmt = sa.select(OrderOffer).where(
            OrderOffer.order_id == order_id,
            OrderOffer.id != winner_offer_id,
            OrderOffer.status == OrderOfferStatus.PENDING,
        )
        for entity in session.execute(stmt).scalars().all():
            entity.status = closed_status
            if entity.responded_at is None:
                entity.responded_at = closed_at

    def list_due_batches(
        self,
        uow: UnitOfWork | None,
        *,
        due_before: datetime,
        limit: int,
    ) -> tuple[DueOfferBatchSnapshot, ...]:
        stmt = (
            sa.select(
                self._order_offers.c.order_id,
                self._order_offers.c.dispatch_batch_no,
                sa.func.min(self._order_offers.c.expires_at).label("expires_at"),
            )
            .where(
                self._order_offers.c.status == OrderOfferStatus.PENDING.value,
                self._order_offers.c.expires_at <= due_before,
            )
            .group_by(self._order_offers.c.order_id, self._order_offers.c.dispatch_batch_no)
            .order_by(sa.func.min(self._order_offers.c.expires_at), self._order_offers.c.order_id)
            .limit(limit)
        )
        if uow is None:
            with self._session_factory() as session:
                rows = session.execute(stmt).mappings().all()
        else:
            rows = require_session(uow).execute(stmt).mappings().all()
        return tuple(
            DueOfferBatchSnapshot(
                order_id=row["order_id"],
                dispatch_batch_no=row["dispatch_batch_no"],
                expires_at=row["expires_at"],
            )
            for row in rows
        )

    def expire_due_batch(
        self,
        uow: UnitOfWork,
        *,
        order_id: UUID,
        dispatch_batch_no: int,
        due_before: datetime,
        expired_at: datetime,
    ) -> tuple[OrderOfferSnapshot, ...]:
        session = require_session(uow)
        stmt = (
            sa.select(OrderOffer)
            .where(
                OrderOffer.order_id == order_id,
                OrderOffer.dispatch_batch_no == dispatch_batch_no,
                OrderOffer.status == OrderOfferStatus.PENDING,
                OrderOffer.expires_at <= due_before,
            )
            .with_for_update()
        )
        entities = session.execute(stmt).scalars().all()
        for entity in entities:
            entity.status = OrderOfferStatus.EXPIRED
            if entity.responded_at is None:
                entity.responded_at = expired_at
        session.flush()
        return tuple(_to_snapshot(entity) for entity in entities)


def _to_snapshot(entity: OrderOffer) -> OrderOfferSnapshot:
    return OrderOfferSnapshot(
        id=entity.id,
        order_id=entity.order_id,
        master_profile_id=entity.master_profile_id,
        dispatch_batch_no=entity.dispatch_batch_no,
        status=entity.status,
        offered_at=entity.offered_at,
        expires_at=entity.expires_at,
        responded_at=entity.responded_at,
    )
