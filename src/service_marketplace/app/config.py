"""Application configuration ownership for the Phase 6 background foundation."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os


_TRUE_VALUES = {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    app_env: str
    app_debug: bool
    database_url: str
    database_echo: bool
    redis_url: str
    celery_broker_url: str
    celery_result_backend: str | None
    celery_outbound_scan_interval_seconds: int
    celery_inactivity_scan_interval_seconds: int
    celery_offer_expiry_scan_interval_seconds: int
    celery_outbound_batch_size: int
    celery_inactivity_batch_size: int
    celery_offer_expiry_batch_size: int
    outbound_max_attempts: int
    outbound_retry_base_delay_seconds: int
    telegram_bot_token: str
    telegram_webhook_secret: str
    telegram_webhook_path: str
    telegram_api_base_url: str
    telegram_parse_mode: str | None
    telegram_conversation_ttl_seconds: int


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in _TRUE_VALUES


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return int(value)


def _get_optional_str(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        app_debug=_get_bool("APP_DEBUG", default=False),
        database_url=os.getenv("DATABASE_URL", ""),
        database_echo=_get_bool("DATABASE_ECHO", default=False),
        redis_url=os.getenv("REDIS_URL", ""),
        celery_broker_url=os.getenv("CELERY_BROKER_URL", ""),
        celery_result_backend=_get_optional_str("CELERY_RESULT_BACKEND"),
        celery_outbound_scan_interval_seconds=_get_int("CELERY_OUTBOUND_SCAN_INTERVAL_SECONDS", default=30),
        celery_inactivity_scan_interval_seconds=_get_int("CELERY_INACTIVITY_SCAN_INTERVAL_SECONDS", default=60),
        celery_offer_expiry_scan_interval_seconds=_get_int("CELERY_OFFER_EXPIRY_SCAN_INTERVAL_SECONDS", default=60),
        celery_outbound_batch_size=_get_int("CELERY_OUTBOUND_BATCH_SIZE", default=50),
        celery_inactivity_batch_size=_get_int("CELERY_INACTIVITY_BATCH_SIZE", default=50),
        celery_offer_expiry_batch_size=_get_int("CELERY_OFFER_EXPIRY_BATCH_SIZE", default=50),
        outbound_max_attempts=_get_int("OUTBOUND_MAX_ATTEMPTS", default=5),
        outbound_retry_base_delay_seconds=_get_int("OUTBOUND_RETRY_BASE_DELAY_SECONDS", default=60),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_webhook_secret=os.getenv("TELEGRAM_WEBHOOK_SECRET", ""),
        telegram_webhook_path=os.getenv("TELEGRAM_WEBHOOK_PATH", "/telegram/webhook"),
        telegram_api_base_url=os.getenv("TELEGRAM_API_BASE_URL", "https://api.telegram.org"),
        telegram_parse_mode=_get_optional_str("TELEGRAM_PARSE_MODE"),
        telegram_conversation_ttl_seconds=_get_int("TELEGRAM_CONVERSATION_TTL_SECONDS", default=900),
    )
