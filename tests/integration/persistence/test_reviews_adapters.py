from __future__ import annotations

import pytest
import sqlalchemy as sa

from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.persistence.rating_projection_store import SqlAlchemyRatingProjectionStore
from service_marketplace.modules.reviews.persistence.review_history_store import SqlAlchemyReviewHistoryStore
from service_marketplace.modules.reviews.persistence.review_store import SqlAlchemyReviewStore
from tests.support.builders import build_review_history_snapshot, build_review_snapshot


@pytest.mark.integration
def test_review_and_history_stores_round_trip(session_factory, uow_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    order_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=refs["master_profile_id"],
                status=OrderStatus.COMPLETED,
                description="Completed order",
                completed_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.commit()

    review_store = SqlAlchemyReviewStore(session_factory)
    history_store = SqlAlchemyReviewHistoryStore(session_factory)
    review = build_review_snapshot(
        order_id=order_id,
        client_profile_id=refs["client_profile_id"],
        master_profile_id=refs["master_profile_id"],
        latest_version_no=1,
        created_at=utc_now,
        updated_at=utc_now,
    )
    history = build_review_history_snapshot(review_id=review.id, version_no=1, stars=5, created_at=utc_now)

    with uow_factory() as uow:
        review_store.add(uow, review)
        history_store.add(uow, history)
        uow.commit()

    assert review_store.get_by_order(None, order_id).id == review.id
    latest = history_store.get_latest_for_review(None, review.id)
    assert latest is not None
    assert latest.version_no == 1
    assert latest.stars == 5


@pytest.mark.integration
def test_rating_projection_store_updates_master_profile(session_factory, uow_factory, tables, seed_reference_data):
    refs = seed_reference_data()
    projection_store = SqlAlchemyRatingProjectionStore()

    with uow_factory() as uow:
        projection_store.update_public_rating(
            uow,
            master_profile_id=refs["master_profile_id"],
            approved_review_count=3,
            average_stars=4.67,
        )
        uow.commit()

    with session_factory() as session:
        row = session.execute(
            sa.select(
                tables["master_profiles"].c.public_rating_count,
                tables["master_profiles"].c.public_rating_avg,
            ).where(tables["master_profiles"].c.id == refs["master_profile_id"])
        ).one()
    assert row.public_rating_count == 3
    assert float(row.public_rating_avg) == 4.67
