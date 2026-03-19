"""Centralized application-service construction for the pre-transport bridge."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.app.config import Settings, get_settings
from service_marketplace.common.clock import SystemClock
from service_marketplace.db.session import create_session_factory
from service_marketplace.db.sqlalchemy_uow import SqlAlchemyUnitOfWorkFactory
from service_marketplace.modules.audit.persistence.event_store import SqlAlchemyAuditEventStore
from service_marketplace.modules.dispatch.application.service import DispatchService
from service_marketplace.modules.dispatch.persistence.assignment_store import SqlAlchemyAssignmentStore
from service_marketplace.modules.dispatch.persistence.candidate_reader import SqlAlchemyDispatchCandidateReader
from service_marketplace.modules.dispatch.persistence.offer_store import SqlAlchemyOfferStore
from service_marketplace.modules.fulfillment.application.service import FulfillmentService
from service_marketplace.modules.notifications.persistence.outbound_event_store import SqlAlchemyOutboundEventStore
from service_marketplace.modules.orders.application.service import OrdersService
from service_marketplace.modules.orders.persistence.catalog_validation_store import SqlAlchemyCatalogValidationStore
from service_marketplace.modules.orders.persistence.order_event_store import SqlAlchemyOrderEventStore
from service_marketplace.modules.orders.persistence.order_store import SqlAlchemyOrderStore


@dataclass(frozen=True, slots=True)
class ApplicationServices:
    session_factory: sessionmaker[Session]
    uow_factory: SqlAlchemyUnitOfWorkFactory
    orders_service: OrdersService
    dispatch_service: DispatchService
    fulfillment_service: FulfillmentService


def build_application_services(settings: Settings | None = None) -> ApplicationServices:
    resolved_settings = settings or get_settings()
    session_factory = create_session_factory(resolved_settings)
    uow_factory = SqlAlchemyUnitOfWorkFactory(session_factory)
    clock = SystemClock()

    audit_store = SqlAlchemyAuditEventStore()
    outbound_event_store = SqlAlchemyOutboundEventStore()

    orders_service = OrdersService(
        order_store=SqlAlchemyOrderStore(session_factory),
        order_event_writer=SqlAlchemyOrderEventStore(),
        catalog_validation=SqlAlchemyCatalogValidationStore(session_factory),
        audit_port=audit_store,
        outbound_event_port=outbound_event_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    dispatch_service = DispatchService(
        orders_service=orders_service,
        candidate_reader=SqlAlchemyDispatchCandidateReader(session_factory),
        offer_store=SqlAlchemyOfferStore(session_factory),
        assignment_store=SqlAlchemyAssignmentStore(session_factory),
        audit_port=audit_store,
        outbound_event_port=outbound_event_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    fulfillment_service = FulfillmentService(
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        audit_port=audit_store,
        outbound_event_port=outbound_event_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    return ApplicationServices(
        session_factory=session_factory,
        uow_factory=uow_factory,
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        fulfillment_service=fulfillment_service,
    )