from __future__ import annotations

from pathlib import Path

import pytest

from service_marketplace.app.config import Settings
from service_marketplace.app.wiring import build_application_services
from tests.support.builders import repo_root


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
def test_wiring_builds_admin_and_optional_telegram_surfaces():
    settings = build_smoke_settings()
    without_telegram = build_application_services(settings, include_telegram=False)
    with_telegram = build_application_services(settings, include_telegram=True)
    admin_transport_path = Path(repo_root()) / "src" / "service_marketplace" / "modules" / "admin" / "transport"

    assert without_telegram.admin_service is not None
    assert without_telegram.telegram_gateway is None
    assert with_telegram.admin_service is not None
    assert with_telegram.telegram_gateway is not None
    assert not admin_transport_path.exists()
