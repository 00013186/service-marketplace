from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from service_marketplace.app.config import Settings
from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.session import create_engine_from_settings
from service_marketplace.db.sqlalchemy_uow import SqlAlchemyUnitOfWorkFactory
from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus


@pytest.fixture(scope="session")
def integration_settings() -> Settings:
    if os.getenv("SERVICE_MARKETPLACE_RUN_INTEGRATION") != "1":
        pytest.skip("Integration tests require SERVICE_MARKETPLACE_RUN_INTEGRATION=1.")
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        pytest.skip("Integration tests require DATABASE_URL.")
    return Settings(
        app_env="test",
        app_debug=False,
        database_url=database_url,
        database_echo=False,
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        celery_broker_url=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
        celery_result_backend=os.getenv("CELERY_RESULT_BACKEND") or None,
        celery_outbound_scan_interval_seconds=30,
        celery_inactivity_scan_interval_seconds=60,
        celery_offer_expiry_scan_interval_seconds=60,
        celery_outbound_batch_size=25,
        celery_inactivity_batch_size=25,
        celery_offer_expiry_batch_size=25,
        outbound_max_attempts=5,
        outbound_retry_base_delay_seconds=60,
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "test-token"),
        telegram_webhook_secret=os.getenv("TELEGRAM_WEBHOOK_SECRET", "test-secret"),
        telegram_webhook_path=os.getenv("TELEGRAM_WEBHOOK_PATH", "/telegram/webhook"),
        telegram_api_base_url=os.getenv("TELEGRAM_API_BASE_URL", "https://api.telegram.org"),
        telegram_parse_mode=os.getenv("TELEGRAM_PARSE_MODE") or None,
        telegram_conversation_ttl_seconds=900,
    )


@pytest.fixture(scope="session")
def integration_engine(integration_settings: Settings):
    engine = create_engine_from_settings(integration_settings)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def session_factory(integration_engine) -> sessionmaker:
    connection = integration_engine.connect()
    transaction = connection.begin()
    factory = sessionmaker(bind=connection, autoflush=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        transaction.rollback()
        connection.close()


@pytest.fixture()
def uow_factory(session_factory: sessionmaker) -> SqlAlchemyUnitOfWorkFactory:
    return SqlAlchemyUnitOfWorkFactory(session_factory)


@pytest.fixture()
def tables():
    return Base.metadata.tables


@pytest.fixture()
def utc_now() -> datetime:
    return datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def seed_reference_data(session_factory: sessionmaker, tables, utc_now: datetime):
    def _seed(*, extra_master_count: int = 0, include_telegram: bool = False):
        client_user_id = uuid4()
        client_profile_id = uuid4()
        master_user_id = uuid4()
        master_profile_id = uuid4()
        service_category_id = uuid4()
        service_area_id = uuid4()
        extra_master_profile_ids: list = []
        with session_factory() as session:
            session.execute(
                tables["users"].insert(),
                [
                    {"id": client_user_id, "is_active": True, "is_admin": False},
                    {"id": master_user_id, "is_active": True, "is_admin": False},
                ],
            )
            session.execute(
                tables["client_profiles"].insert().values(
                    id=client_profile_id,
                    user_id=client_user_id,
                    created_at=utc_now,
                    updated_at=utc_now,
                )
            )
            session.execute(
                tables["master_profiles"].insert().values(
                    id=master_profile_id,
                    user_id=master_user_id,
                    public_display_name="Primary Master",
                    lifecycle_status=MasterLifecycleStatus.ACTIVE,
                    availability_status=MasterAvailabilityStatus.AVAILABLE,
                    reliability_score_current=50,
                    public_rating_avg=0,
                    public_rating_count=0,
                    created_at=utc_now,
                    updated_at=utc_now,
                )
            )
            for index in range(extra_master_count):
                extra_user_id = uuid4()
                extra_profile_id = uuid4()
                extra_master_profile_ids.append(extra_profile_id)
                session.execute(
                    tables["users"].insert().values(id=extra_user_id, is_active=True, is_admin=False)
                )
                session.execute(
                    tables["master_profiles"].insert().values(
                        id=extra_profile_id,
                        user_id=extra_user_id,
                        public_display_name=f"Extra Master {index + 1}",
                        lifecycle_status=MasterLifecycleStatus.ACTIVE,
                        availability_status=MasterAvailabilityStatus.AVAILABLE,
                        reliability_score_current=50,
                        public_rating_avg=0,
                        public_rating_count=0,
                        created_at=utc_now,
                        updated_at=utc_now,
                    )
                )
            session.execute(
                tables["service_categories"].insert().values(
                    id=service_category_id,
                    parent_id=None,
                    slug=f"category-{service_category_id.hex[:8]}",
                    name="Plumbing",
                    is_active=True,
                    sort_order=1,
                    created_at=utc_now,
                    updated_at=utc_now,
                )
            )
            session.execute(
                tables["service_areas"].insert().values(
                    id=service_area_id,
                    slug=f"area-{service_area_id.hex[:8]}",
                    city_name="Tashkent",
                    district_name="Mirzo Ulugbek",
                    is_active=True,
                    created_at=utc_now,
                    updated_at=utc_now,
                )
            )
            session.execute(
                tables["system_settings"].insert(),
                [
                    {
                        "id": uuid4(),
                        "key": "dispatch_offer_expiry_policy",
                        "value_json": {"timeout_minutes": 10},
                        "description": "Integration test offer expiry policy",
                        "created_at": utc_now,
                        "updated_at": utc_now,
                    },
                    {
                        "id": uuid4(),
                        "key": "reliability_policy",
                        "value_json": {"baseline_score": 50, "minimum_score": 0, "maximum_score": 100},
                        "description": "Integration test reliability policy",
                        "created_at": utc_now,
                        "updated_at": utc_now,
                    },
                ],
            )
            if include_telegram:
                account_rows = [
                    {
                        "id": uuid4(),
                        "user_id": client_user_id,
                        "telegram_user_id": 101001,
                        "telegram_chat_id": 201001,
                        "username": "client_test",
                        "first_name": "Client",
                        "last_name": "Test",
                        "language_code": "en",
                        "created_at": utc_now,
                        "updated_at": utc_now,
                    },
                    {
                        "id": uuid4(),
                        "user_id": master_user_id,
                        "telegram_user_id": 101002,
                        "telegram_chat_id": 201002,
                        "username": "master_test",
                        "first_name": "Master",
                        "last_name": "Test",
                        "language_code": "en",
                        "created_at": utc_now,
                        "updated_at": utc_now,
                    },
                ]
                session.execute(tables["telegram_accounts"].insert(), account_rows)
            session.commit()
        return {
            "client_user_id": client_user_id,
            "client_profile_id": client_profile_id,
            "master_user_id": master_user_id,
            "master_profile_id": master_profile_id,
            "extra_master_profile_ids": tuple(extra_master_profile_ids),
            "service_category_id": service_category_id,
            "service_area_id": service_area_id,
        }

    return _seed
