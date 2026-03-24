"""Centralized application-service, worker, Telegram transport, and admin tooling construction."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import APIRouter
from redis import Redis
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.app.config import Settings, get_settings
from service_marketplace.common.clock import SystemClock
from service_marketplace.db.session import create_session_factory
from service_marketplace.db.sqlalchemy_uow import SqlAlchemyUnitOfWorkFactory
from service_marketplace.modules.admin.application.service import AdminService
from service_marketplace.modules.admin.queries.query_store import SqlAlchemyAdminQueryStore
from service_marketplace.modules.audit.persistence.event_store import SqlAlchemyAuditEventStore
from service_marketplace.modules.audit.queries.timeline_query import SqlAlchemyAuditTimelineQuery
from service_marketplace.modules.dispatch.application.service import DispatchService
from service_marketplace.modules.dispatch.persistence.assignment_store import SqlAlchemyAssignmentStore
from service_marketplace.modules.dispatch.persistence.candidate_reader import SqlAlchemyDispatchCandidateReader
from service_marketplace.modules.dispatch.persistence.offer_expiry_policy_reader import SqlAlchemyOfferExpiryPolicyReader
from service_marketplace.modules.dispatch.persistence.offer_store import SqlAlchemyOfferStore
from service_marketplace.modules.fulfillment.application.service import FulfillmentService
from service_marketplace.modules.masters.application.service import MastersService
from service_marketplace.modules.masters.persistence.profile_store import SqlAlchemyMasterProfileStore
from service_marketplace.modules.notifications.application.service import NotificationsService
from service_marketplace.modules.notifications.persistence.delivery_query import SqlAlchemyNotificationDeliveryQuery
from service_marketplace.modules.notifications.persistence.outbound_event_store import SqlAlchemyOutboundEventStore
from service_marketplace.modules.notifications.transport.telegram_sender import TelegramNotificationSender
from service_marketplace.modules.orders.application.service import OrdersService
from service_marketplace.modules.orders.persistence.catalog_validation_store import SqlAlchemyCatalogValidationStore
from service_marketplace.modules.orders.persistence.order_event_store import SqlAlchemyOrderEventStore
from service_marketplace.modules.orders.persistence.order_store import SqlAlchemyOrderStore
from service_marketplace.modules.penalties.application.deadline_service import PenaltyDeadlineService
from service_marketplace.modules.penalties.application.service import PenaltiesService
from service_marketplace.modules.penalties.persistence.inactivity_target_reader import SqlAlchemyInactivityPenaltyTargetReader
from service_marketplace.modules.penalties.persistence.penalty_event_store import SqlAlchemyPenaltyEventStore
from service_marketplace.modules.penalties.persistence.rule_store import SqlAlchemyPenaltyRuleStore
from service_marketplace.modules.reliability.application.service import ReliabilityService
from service_marketplace.modules.reliability.persistence.ledger_store import SqlAlchemyReliabilityLedgerStore
from service_marketplace.modules.reliability.persistence.projection_store import SqlAlchemyReliabilityProjectionStore
from service_marketplace.modules.reliability.persistence.settings_reader import SqlAlchemyReliabilitySettingsReader
from service_marketplace.modules.reliability.persistence.snapshot_store import SqlAlchemyReliabilitySnapshotStore
from service_marketplace.modules.reviews.application.service import ReviewsService
from service_marketplace.modules.reviews.persistence.rating_projection_store import SqlAlchemyRatingProjectionStore
from service_marketplace.modules.reviews.persistence.review_history_store import SqlAlchemyReviewHistoryStore
from service_marketplace.modules.reviews.persistence.review_store import SqlAlchemyReviewStore
from service_marketplace.modules.telegram_gateway.application.master_offer_flow import MasterOfferFlow
from service_marketplace.modules.telegram_gateway.application.order_creation_flow import OrderCreationFlow
from service_marketplace.modules.telegram_gateway.application.service import TelegramGatewayService
from service_marketplace.modules.telegram_gateway.application.status_flow import StatusFlow
from service_marketplace.modules.telegram_gateway.persistence.processed_update_store import SqlAlchemyProcessedUpdateStore
from service_marketplace.modules.telegram_gateway.persistence.query_store import SqlAlchemyTelegramQueryStore
from service_marketplace.modules.telegram_gateway.transport.bot_client import TelegramBotClient
from service_marketplace.modules.telegram_gateway.transport.client_handlers import ClientHandlers
from service_marketplace.modules.telegram_gateway.transport.conversation_state import RedisConversationStateStore
from service_marketplace.modules.telegram_gateway.transport.master_handlers import MasterHandlers
from service_marketplace.modules.telegram_gateway.transport.router import TelegramTransportRouter
from service_marketplace.modules.telegram_gateway.transport.webhook import create_webhook_router


@dataclass(frozen=True, slots=True)
class TelegramGatewayComponents:
    service: TelegramGatewayService
    bot_client: TelegramBotClient
    webhook_router: APIRouter


@dataclass(frozen=True, slots=True)
class ApplicationServices:
    session_factory: sessionmaker[Session]
    uow_factory: SqlAlchemyUnitOfWorkFactory
    orders_service: OrdersService
    dispatch_service: DispatchService
    fulfillment_service: FulfillmentService
    masters_service: MastersService
    reviews_service: ReviewsService
    reliability_service: ReliabilityService
    penalties_deadline_service: PenaltyDeadlineService
    penalties_service: PenaltiesService
    notifications_service: NotificationsService
    audit_timeline_query: SqlAlchemyAuditTimelineQuery
    admin_service: AdminService
    telegram_gateway: TelegramGatewayComponents | None


def build_application_services(settings: Settings | None = None, *, include_telegram: bool = True) -> ApplicationServices:
    resolved_settings = settings or get_settings()
    session_factory = create_session_factory(resolved_settings)
    uow_factory = SqlAlchemyUnitOfWorkFactory(session_factory)
    clock = SystemClock()

    audit_store = SqlAlchemyAuditEventStore()
    audit_timeline_query = SqlAlchemyAuditTimelineQuery(session_factory)
    outbound_event_store = SqlAlchemyOutboundEventStore()
    penalty_rule_store = SqlAlchemyPenaltyRuleStore(session_factory)
    penalties_deadline_service = PenaltyDeadlineService(rule_store=penalty_rule_store)

    masters_service = MastersService(
        profile_store=SqlAlchemyMasterProfileStore(session_factory),
        audit=audit_store,
        uow_factory=uow_factory,
    )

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
        assignment_deadline_port=penalties_deadline_service,
        offer_expiry_policy_port=SqlAlchemyOfferExpiryPolicyReader(session_factory),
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

    reviews_service = ReviewsService(
        review_store=SqlAlchemyReviewStore(session_factory),
        review_history_store=SqlAlchemyReviewHistoryStore(session_factory),
        orders_service=orders_service,
        rating_projection=SqlAlchemyRatingProjectionStore(),
        audit=audit_store,
        outbound_events=outbound_event_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    reliability_service = ReliabilityService(
        ledger_store=SqlAlchemyReliabilityLedgerStore(),
        snapshot_store=SqlAlchemyReliabilitySnapshotStore(),
        projection=SqlAlchemyReliabilityProjectionStore(),
        settings_reader=SqlAlchemyReliabilitySettingsReader(session_factory),
        audit=audit_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    penalties_service = PenaltiesService(
        rule_store=penalty_rule_store,
        penalty_event_store=SqlAlchemyPenaltyEventStore(),
        inactivity_target_reader=SqlAlchemyInactivityPenaltyTargetReader(session_factory),
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        reliability_service=reliability_service,
        audit=audit_store,
        outbound_events=outbound_event_store,
        uow_factory=uow_factory,
        clock=clock,
    )

    notifications_service = NotificationsService(
        outbound_store=outbound_event_store,
        delivery_query=SqlAlchemyNotificationDeliveryQuery(session_factory),
        telegram_sender=TelegramNotificationSender(
            bot_token=resolved_settings.telegram_bot_token,
            api_base_url=resolved_settings.telegram_api_base_url,
        ),
        audit=audit_store,
        uow_factory=uow_factory,
        clock=clock,
        max_attempts=resolved_settings.outbound_max_attempts,
        retry_base_delay_seconds=resolved_settings.outbound_retry_base_delay_seconds,
    )

    admin_service = AdminService(
        masters_service=masters_service,
        reviews_service=reviews_service,
        penalties_service=penalties_service,
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        audit_timeline_query=audit_timeline_query,
        admin_query=SqlAlchemyAdminQueryStore(session_factory),
        uow_factory=uow_factory,
        clock=clock,
    )

    telegram_gateway: TelegramGatewayComponents | None = None
    if include_telegram:
        telegram_query_store = SqlAlchemyTelegramQueryStore(session_factory)
        processed_update_store = SqlAlchemyProcessedUpdateStore(session_factory)
        redis_client = _build_redis_client(resolved_settings)
        conversation_state_store = RedisConversationStateStore(redis_client)
        order_creation_flow = OrderCreationFlow(
            query_port=telegram_query_store,
            orders_service=orders_service,
            dispatch_service=dispatch_service,
            clock=clock,
        )
        master_offer_flow = MasterOfferFlow(
            query_port=telegram_query_store,
            dispatch_service=dispatch_service,
            clock=clock,
        )
        status_flow = StatusFlow(query_port=telegram_query_store)
        telegram_gateway_service = TelegramGatewayService(
            processed_update_store=processed_update_store,
            conversation_state_store=conversation_state_store,
            query_port=telegram_query_store,
            order_creation_flow=order_creation_flow,
            master_offer_flow=master_offer_flow,
            status_flow=status_flow,
            clock=clock,
            conversation_ttl_seconds=resolved_settings.telegram_conversation_ttl_seconds,
        )
        bot_client = TelegramBotClient(
            bot_token=resolved_settings.telegram_bot_token,
            api_base_url=resolved_settings.telegram_api_base_url,
        )
        client_handlers = ClientHandlers(
            gateway_service=telegram_gateway_service,
            default_parse_mode=resolved_settings.telegram_parse_mode,
        )
        master_handlers = MasterHandlers(
            gateway_service=telegram_gateway_service,
            default_parse_mode=resolved_settings.telegram_parse_mode,
        )
        transport_router = TelegramTransportRouter(
            client_handlers=client_handlers,
            master_handlers=master_handlers,
        )
        webhook_router = create_webhook_router(
            webhook_path=resolved_settings.telegram_webhook_path,
            webhook_secret=resolved_settings.telegram_webhook_secret,
            gateway_service=telegram_gateway_service,
            transport_router=transport_router,
            bot_client=bot_client,
        )
        telegram_gateway = TelegramGatewayComponents(
            service=telegram_gateway_service,
            bot_client=bot_client,
            webhook_router=webhook_router,
        )

    return ApplicationServices(
        session_factory=session_factory,
        uow_factory=uow_factory,
        orders_service=orders_service,
        dispatch_service=dispatch_service,
        fulfillment_service=fulfillment_service,
        masters_service=masters_service,
        reviews_service=reviews_service,
        reliability_service=reliability_service,
        penalties_deadline_service=penalties_deadline_service,
        penalties_service=penalties_service,
        notifications_service=notifications_service,
        audit_timeline_query=audit_timeline_query,
        admin_service=admin_service,
        telegram_gateway=telegram_gateway,
    )


def _build_redis_client(settings: Settings) -> Redis:
    if not settings.redis_url:
        raise RuntimeError("REDIS_URL is not configured.")
    return Redis.from_url(settings.redis_url, decode_responses=True)
