from __future__ import annotations

import pytest

from service_marketplace.app.wiring import build_application_services


@pytest.mark.integration
def test_application_services_build_with_and_without_telegram(integration_settings):
    without_telegram = build_application_services(integration_settings, include_telegram=False)
    with_telegram = build_application_services(integration_settings, include_telegram=True)

    assert without_telegram.orders_service is not None
    assert without_telegram.admin_service is not None
    assert without_telegram.telegram_gateway is None

    assert with_telegram.notifications_service is not None
    assert with_telegram.admin_service is not None
    assert with_telegram.telegram_gateway is not None
    assert with_telegram.telegram_gateway.webhook_router is not None
