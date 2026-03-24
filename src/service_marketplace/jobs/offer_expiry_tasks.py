"""Thin Celery entrypoint for dispatch offer-expiry execution."""

from __future__ import annotations

from service_marketplace.app.config import get_settings
from service_marketplace.app.wiring import build_application_services
from service_marketplace.jobs.celery_app import celery_app
from service_marketplace.modules.dispatch.application.dto import ProcessDueOfferExpiriesCommand


@celery_app.task(name="service_marketplace.jobs.offer_expiry.process_batch")
def process_due_offer_expiries_batch() -> dict[str, int]:
    settings = get_settings()
    services = build_application_services(settings, include_telegram=False)
    result = services.dispatch_service.process_due_offer_expiries(
        ProcessDueOfferExpiriesCommand(
            limit=settings.celery_offer_expiry_batch_size,
            actor_ref="phase6.celery.offer_expiry",
        )
    )
    return {
        "processed_batches": result.processed_batches,
        "skipped_batches": result.skipped_batches,
        "expired_orders": len(result.expired_order_ids),
        "redispatched_orders": len(result.redispatched_order_ids),
    }

