"""Thin Celery entrypoint for inactivity penalty execution."""

from __future__ import annotations

from service_marketplace.app.config import get_settings
from service_marketplace.app.wiring import build_application_services
from service_marketplace.jobs.celery_app import celery_app
from service_marketplace.modules.penalties.application.dto import ProcessDueInactivityPenaltiesCommand


@celery_app.task(name="service_marketplace.jobs.inactivity.process_batch")
def process_due_inactivity_penalties_batch() -> dict[str, int]:
    settings = get_settings()
    services = build_application_services(settings, include_telegram=False)
    result = services.penalties_service.process_due_inactivity_penalties(
        ProcessDueInactivityPenaltiesCommand(
            limit=settings.celery_inactivity_batch_size,
            actor_ref="phase6.celery.inactivity",
        )
    )
    return {
        "scanned_targets": result.scanned_targets,
        "applied_count": result.applied_count,
        "skipped_count": result.skipped_count,
    }

