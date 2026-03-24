from __future__ import annotations

import pytest

from service_marketplace.app.config import Settings
from service_marketplace.app.http import create_app
from service_marketplace.jobs import inactivity_tasks, offer_expiry_tasks, outbound_tasks
from service_marketplace.jobs.celery_app import create_celery_app


def build_smoke_settings() -> Settings:
    return Settings(
        app_env="test",
        app_debug=False,
        database_url="sqlite+pysqlite:///:memory:",
        database_echo=False,
        redis_url="redis://localhost:6379/0",
        celery_broker_url="redis://localhost:6379/0",
        celery_result_backend="redis://localhost:6379/1",
        celery_outbound_scan_interval_seconds=30,
        celery_inactivity_scan_interval_seconds=60,
        celery_offer_expiry_scan_interval_seconds=60,
        celery_outbound_batch_size=10,
        celery_inactivity_batch_size=10,
        celery_offer_expiry_batch_size=10,
        outbound_max_attempts=5,
        outbound_retry_base_delay_seconds=60,
        telegram_bot_token="test-token",
        telegram_webhook_secret="test-secret",
        telegram_webhook_path="/telegram/webhook",
        telegram_api_base_url="https://api.telegram.org",
        telegram_parse_mode="HTML",
        telegram_conversation_ttl_seconds=900,
    )


@pytest.mark.smoke
def test_http_app_and_worker_entrypoints_build():
    settings = build_smoke_settings()
    app = create_app(settings)
    celery_app = create_celery_app(settings)
    route_paths = {route.path for route in app.router.routes}

    assert settings.telegram_webhook_path in route_paths
    assert set(celery_app.conf.beat_schedule) == {
        "phase6-outbound-events",
        "phase6-inactivity-scan",
        "phase6-offer-expiry",
    }
    assert callable(outbound_tasks.process_outbound_events_batch)
    assert callable(inactivity_tasks.process_due_inactivity_penalties_batch)
    assert callable(offer_expiry_tasks.process_due_offer_expiries_batch)
