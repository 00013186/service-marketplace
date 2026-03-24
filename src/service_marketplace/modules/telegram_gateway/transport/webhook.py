"""FastAPI webhook entrypoint for Telegram updates."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from service_marketplace.modules.telegram_gateway.application.service import TelegramGatewayService
from service_marketplace.modules.telegram_gateway.transport.bot_client import TelegramBotClient
from service_marketplace.modules.telegram_gateway.transport.parser import parse_update
from service_marketplace.modules.telegram_gateway.transport.router import TelegramTransportRouter
from service_marketplace.modules.telegram_gateway.transport.schemas import TelegramUpdatePayload


_SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"


def create_webhook_router(
    *,
    webhook_path: str,
    webhook_secret: str,
    gateway_service: TelegramGatewayService,
    transport_router: TelegramTransportRouter,
    bot_client: TelegramBotClient,
) -> APIRouter:
    router = APIRouter()

    @router.post(webhook_path)
    def telegram_webhook(
        payload: TelegramUpdatePayload,
        telegram_secret: Annotated[str | None, Header(alias=_SECRET_HEADER)] = None,
    ) -> dict[str, bool]:
        if webhook_secret and telegram_secret != webhook_secret:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Telegram webhook secret.",
            )

        update = parse_update(payload)
        if update is None:
            return {"ok": True}

        response_plan = transport_router.dispatch(update)
        bot_client.execute_response_plan(response_plan)
        gateway_service.mark_processed(update)
        return {"ok": True}

    return router