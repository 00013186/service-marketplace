"""FastAPI app factory for the Phase 5 Telegram transport foundation."""

from __future__ import annotations

from fastapi import FastAPI

from service_marketplace.app.config import Settings
from service_marketplace.app.wiring import build_application_services



def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="Service Marketplace Backend")
    services = build_application_services(settings)
    app.include_router(services.telegram_gateway.webhook_router)
    return app