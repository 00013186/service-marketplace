"""Concrete order aggregate persistence adapter."""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.orders.application.dto import OrderSnapshot
from service_marketplace.modules.orders.domain.errors import OrderNotFoundError
from service_marketplace.modules.orders.persistence.models import Order


class SqlAlchemyOrderStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def add(self, uow: UnitOfWork, order: OrderSnapshot) -> None:
        session = require_session(uow)
        session.add(_build_order_entity(order))

    def get(self, uow: UnitOfWork | None, order_id: UUID, *, for_update: bool = False) -> OrderSnapshot | None:
        stmt = sa.select(Order).where(Order.id == order_id)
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

    def save(self, uow: UnitOfWork, order: OrderSnapshot) -> None:
        session = require_session(uow)
        entity = session.get(Order, order.id)
        if entity is None:
            raise OrderNotFoundError(f"Order not found: {order.id}")
        _apply_snapshot(entity, order)


def _build_order_entity(order: OrderSnapshot) -> Order:
    return Order(
        id=order.id,
        client_profile_id=order.client_profile_id,
        service_category_id=order.service_category_id,
        service_area_id=order.service_area_id,
        assigned_master_profile_id=order.assigned_master_profile_id,
        status=order.status,
        description=order.description,
        budget_note=order.budget_note,
        address_text=order.address_text,
        last_meaningful_master_action_at=order.last_meaningful_master_action_at,
        next_master_action_due_at=order.next_master_action_due_at,
        completed_at=order.completed_at,
        canceled_at=order.canceled_at,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


def _apply_snapshot(entity: Order, order: OrderSnapshot) -> None:
    entity.client_profile_id = order.client_profile_id
    entity.service_category_id = order.service_category_id
    entity.service_area_id = order.service_area_id
    entity.assigned_master_profile_id = order.assigned_master_profile_id
    entity.status = order.status
    entity.description = order.description
    entity.budget_note = order.budget_note
    entity.address_text = order.address_text
    entity.last_meaningful_master_action_at = order.last_meaningful_master_action_at
    entity.next_master_action_due_at = order.next_master_action_due_at
    entity.completed_at = order.completed_at
    entity.canceled_at = order.canceled_at
    if order.created_at is not None:
        entity.created_at = order.created_at
    if order.updated_at is not None:
        entity.updated_at = order.updated_at


def _to_snapshot(entity: Order) -> OrderSnapshot:
    return OrderSnapshot(
        id=entity.id,
        client_profile_id=entity.client_profile_id,
        service_category_id=entity.service_category_id,
        service_area_id=entity.service_area_id,
        assigned_master_profile_id=entity.assigned_master_profile_id,
        status=entity.status,
        description=entity.description,
        budget_note=entity.budget_note,
        address_text=entity.address_text,
        last_meaningful_master_action_at=entity.last_meaningful_master_action_at,
        next_master_action_due_at=entity.next_master_action_due_at,
        completed_at=entity.completed_at,
        canceled_at=entity.canceled_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )