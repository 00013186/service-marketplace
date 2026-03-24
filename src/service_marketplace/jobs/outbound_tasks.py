"""Thin Celery entrypoint for outbound event processing."""

from __future__ import annotations

from service_marketplace.app.config import get_settings
from service_marketplace.app.wiring import build_application_services
from service_marketplace.jobs.celery_app import celery_app
from service_marketplace.modules.notifications.application.dto import ProcessOutboundEventsCommand


@celery_app.task(name="service_marketplace.jobs.outbound.process_batch")
def process_outbound_events_batch() -> dict[str, int]:
    settings = get_settings()
    services = build_application_services(settings, include_telegram=False)
    result = services.notifications_service.process_outbound_events(
        ProcessOutboundEventsCommand(batch_size=settings.celery_outbound_batch_size)
    )
    return {
        "claimed_count": result.claimed_count,
        "sent_count": result.sent_count,
        "retried_count": result.retried_count,
        "failed_count": result.failed_count,
    }

