"""Admin application dependency ports."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.common.clock import Clock
from service_marketplace.db.uow import UnitOfWorkFactory
from service_marketplace.modules.admin.queries.dto import (
    ListMasterCasesQuery,
    ListOrderCasesQuery,
    ListPenaltyCasesQuery,
    ListReviewCasesQuery,
    MasterAdminCase,
    OrderOperationalCase,
    PenaltyAdminCase,
    ReviewModerationCase,
)
from service_marketplace.modules.audit.public import AuditTimelinePublicQuery
from service_marketplace.modules.dispatch.public import DispatchPublicService
from service_marketplace.modules.masters.public import MastersPublicService
from service_marketplace.modules.orders.public import OrdersPublicService
from service_marketplace.modules.penalties.public import PenaltiesPublicService
from service_marketplace.modules.reviews.public import ReviewsPublicService


class AdminQueryPort(Protocol):
    def list_master_cases(self, query: ListMasterCasesQuery) -> tuple[MasterAdminCase, ...]:
        ...

    def list_review_cases(self, query: ListReviewCasesQuery) -> tuple[ReviewModerationCase, ...]:
        ...

    def list_penalty_cases(self, query: ListPenaltyCasesQuery) -> tuple[PenaltyAdminCase, ...]:
        ...

    def list_order_cases(self, query: ListOrderCasesQuery) -> tuple[OrderOperationalCase, ...]:
        ...


class MastersServicePort(MastersPublicService, Protocol):
    pass


class ReviewsServicePort(ReviewsPublicService, Protocol):
    pass


class PenaltiesServicePort(PenaltiesPublicService, Protocol):
    pass


class OrdersServicePort(OrdersPublicService, Protocol):
    pass


class DispatchServicePort(DispatchPublicService, Protocol):
    pass


class AuditTimelineQueryPort(AuditTimelinePublicQuery, Protocol):
    pass


class AdminUnitOfWorkFactory(UnitOfWorkFactory, Protocol):
    pass


class ClockPort(Clock, Protocol):
    pass
