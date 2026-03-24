from __future__ import annotations

from datetime import datetime, timezone

import pytest

from tests.support.fakes import FakeClock


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def fake_clock(fixed_now: datetime) -> FakeClock:
    return FakeClock(fixed_now)


@pytest.fixture
def actor_ref() -> str:
    return "test-admin"
