"""Application configuration ownership for the Phase 2 database foundation."""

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


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in _TRUE_VALUES


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        app_debug=_get_bool("APP_DEBUG", default=False),
        database_url=os.getenv("DATABASE_URL", ""),
        database_echo=_get_bool("DATABASE_ECHO", default=False),
    )
