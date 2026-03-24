"""Dispatch application dependency ports."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Protocol, Sequence
from uuid import UUID

from service_marketplace.db.uow import UnitOfWork, UnitOfWorkFactory
from service_marketplace.modules.dispatch.application.dto import (
    AssignmentCreation,
    DueOfferBatchSnapshot,
    OrderAssignmentSnapshot,
    OrderOfferSnapshot,
    OfferCreation,
    OutboundDispatchEvent,
)
from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate
from service_marketplace.modules.dispatch.domain.enums import OrderOfferStatus
from service_marketplace.modules.orders.public import OrdersPublicService


class EligibleMasterReaderPort(Protocol):
    def list_candidates(
        self,
        uow: UnitOfWork | None,
        *,
        service_category_id: UUID,
        service_area_id: UUID,
        excluded_master_ids: frozenset[UUID],
    ) -> Sequence[DispatchCandidate]:
        ...


class OfferStorePort(Protocol):
    def list_master_ids_for_order(self, uow: UnitOfWork | None, order_id: UUID) -> frozenset[UUID]:
        ...

    def next_batch_no(self, uow: UnitOfWork, order_id: UUID) -> int:
        ...

    def create_offers(
        self,
        uow: UnitOfWork,
        offers: Sequence[OfferCreation],
    ) -> tuple[OrderOfferSnapshot, ...]:
        ...

    def get(
        self,
        uow: UnitOfWork | None,
        offer_id: UUID,
        *,
        for_update: bool = False,
    ) -> OrderOfferSnapshot | None:
        ...

    def mark_accepted(
        self,
        uow: UnitOfWork,
        offer_id: UUID,
        *,
        responded_at: datetime,
    ) -> OrderOfferSnapshot:
        ...

    def close_other_open_offers(
        self,
        uow: UnitOfWork,
        *,
        order_id: UUID,
        winner_offer_id: UUID,
        closed_at: datetime,
        closed_status: OrderOfferStatus,
    ) -> None:
        ...

    def list_due_batches(
        self,
        uow: UnitOfWork | None,
        *,
        due_before: datetime,
        limit: int,
    ) -> tuple[DueOfferBatchSnapshot, ...]:
        ...

    def expire_due_batch(
        self,
        uow: UnitOfWork,
        *,
        order_id: UUID,
        dispatch_batch_no: int,
        due_before: datetime,
        expired_at: datetime,
    ) -> tuple[OrderOfferSnapshot, ...]:
        ...


class AssignmentStorePort(Protocol):
    def get_active_by_order(
        self,
        uow: UnitOfWork | None,
        order_id: UUID,
        *,
        for_update: bool = False,
    ) -> OrderAssignmentSnapshot | None:
        ...

    def get_active_by_master(
        self,
        uow: UnitOfWork | None,
        master_profile_id: UUID,
        *,
        for_update: bool = False,
    ) -> OrderAssignmentSnapshot | None:
        ...

    def create(self, uow: UnitOfWork, assignment: AssignmentCreation) -> OrderAssignmentSnapshot:
        ...

    def revoke(
        self,
        uow: UnitOfWork,
        assignment_id: UUID,
        *,
        revoked_at: datetime,
        revoked_reason: str,
    ) -> OrderAssignmentSnapshot:
        ...


class AssignmentDeadlinePort(Protocol):
    def resolve_next_master_action_due_at(
        self,
        *,
        accepted_at: datetime,
        uow: UnitOfWork | None = None,
    ) -> datetime:
        ...


class OfferExpiryPolicyPort(Protocol):
    def resolve_offer_expires_at(
        self,
        *,
        offered_at: datetime,
        uow: UnitOfWork | None = None,
    ) -> datetime:
        ...


class AuditPort(Protocol):
    def write(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_type: str,
        aggregate_id: UUID,
        actor_type: str | None,
        actor_ref: str | None,
        payload: Mapping[str, Any] | None = None,
    ) -> None:
        ...


class OutboundEventPort(Protocol):
    def enqueue(self, uow: UnitOfWork, event: OutboundDispatchEvent) -> None:
        ...


class DispatchUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass


class OrdersServicePort(OrdersPublicService, Protocol):
    pass
