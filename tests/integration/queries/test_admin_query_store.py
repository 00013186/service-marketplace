from __future__ import annotations

import pytest

from service_marketplace.modules.admin.queries.dto import ListMasterCasesQuery, ListOrderCasesQuery, ListPenaltyCasesQuery, ListReviewCasesQuery
from service_marketplace.modules.admin.queries.query_store import SqlAlchemyAdminQueryStore
from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus


@pytest.mark.integration
def test_admin_query_store_reads_operational_cases(session_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    suspended_user_id = __import__("uuid").uuid4()
    suspended_master_id = __import__("uuid").uuid4()
    order_id = __import__("uuid").uuid4()
    review_id = __import__("uuid").uuid4()
    penalty_event_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["users"].insert().values(id=suspended_user_id, is_active=True, is_admin=False)
        )
        session.execute(
            tables["master_profiles"].insert().values(
                id=suspended_master_id,
                user_id=suspended_user_id,
                public_display_name="Suspended Master",
                lifecycle_status=MasterLifecycleStatus.SUSPENDED,
                availability_status=MasterAvailabilityStatus.OFFLINE,
                reliability_score_current=10,
                public_rating_avg=1,
                public_rating_count=1,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=refs["master_profile_id"],
                status=OrderStatus.ASSIGNED,
                description="Operational case",
                next_master_action_due_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["reviews"].insert().values(
                id=review_id,
                order_id=order_id,
                client_profile_id=refs["client_profile_id"],
                master_profile_id=refs["master_profile_id"],
                latest_version_no=1,
                edit_window_ends_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["review_history"].insert().values(
                id=__import__("uuid").uuid4(),
                review_id=review_id,
                version_no=1,
                stars=4,
                comment_text="Needs review",
                moderation_status=ReviewModerationStatus.APPROVED,
                created_at=utc_now,
            )
        )
        session.execute(
            tables["penalty_events"].insert().values(
                id=penalty_event_id,
                penalty_rule_id=None,
                order_id=order_id,
                master_profile_id=refs["master_profile_id"],
                order_assignment_id=None,
                rule_code="inactivity_1h",
                rule_snapshot_json={"reliability_delta": -10},
                created_at=utc_now,
                waived_at=None,
                waive_reason=None,
            )
        )
        session.commit()

    query_store = SqlAlchemyAdminQueryStore(session_factory)
    master_cases = query_store.list_master_cases(ListMasterCasesQuery(limit=10))
    review_cases = query_store.list_review_cases(ListReviewCasesQuery(limit=10))
    penalty_cases = query_store.list_penalty_cases(ListPenaltyCasesQuery(limit=10))
    order_cases = query_store.list_order_cases(ListOrderCasesQuery(limit=10))

    assert any(case.master_profile_id == suspended_master_id for case in master_cases)
    assert any(case.review_id == review_id for case in review_cases)
    assert any(case.penalty_event_id == penalty_event_id for case in penalty_cases)
    assert any(case.order_id == order_id for case in order_cases)
