"""Celery bootstrap for Phase 6 background execution."""

from __future__ import annotations

from datetime import timedelta

from celery import Celery

from service_marketplace.app.config import Settings, get_settings


def create_celery_app(settings: Settings | None = None) -> Celery:
    resolved_settings = settings or get_settings()
    celery_app = Celery(
        "service_marketplace",
        broker=resolved_settings.celery_broker_url,
        backend=resolved_settings.celery_result_backend,
        include=[
            "service_marketplace.jobs.outbound_tasks",
            "service_marketplace.jobs.inactivity_tasks",
            "service_marketplace.jobs.offer_expiry_tasks",
        ],
    )
    celery_app.conf.update(
        enable_utc=True,
        task_acks_late=True,
        task_default_queue="service_marketplace",
        beat_schedule={
            "phase6-outbound-events": {
                "task": "service_marketplace.jobs.outbound.process_batch",
                "schedule": timedelta(seconds=resolved_settings.celery_outbound_scan_interval_seconds),
            },
            "phase6-inactivity-scan": {
                "task": "service_marketplace.jobs.inactivity.process_batch",
                "schedule": timedelta(seconds=resolved_settings.celery_inactivity_scan_interval_seconds),
            },
            "phase6-offer-expiry": {
                "task": "service_marketplace.jobs.offer_expiry.process_batch",
                "schedule": timedelta(seconds=resolved_settings.celery_offer_expiry_scan_interval_seconds),
            },
        },
    )
    return celery_app


celery_app = create_celery_app()
