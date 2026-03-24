from __future__ import annotations

import pytest

from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.penalties.persistence.inactivity_target_reader import SqlAlchemyInactivityPenaltyTargetReader
from service_marketplace.modules.penalties.persistence.penalty_event_store import SqlAlchemyPenaltyEventStore
from service_marketplace.modules.penalties.persistence.rule_store import SqlAlchemyPenaltyRuleStore
from tests.support.builders import build_penalty_event_snapshot


@pytest.mark.integration
def test_penalty_rule_and_event_stores_round_trip(session_factory, uow_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    order_id = __import__("uuid").uuid4()
    assignment_id = __import__("uuid").uuid4()
    rule_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=refs["master_profile_id"],
                status=OrderStatus.ASSIGNED,
                description="Penalty target",
                next_master_action_due_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["order_assignments"].insert().values(
                id=assignment_id,
                order_id=order_id,
                master_profile_id=refs["master_profile_id"],
                status=OrderAssignmentStatus.ACTIVE,
                assigned_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["penalty_rules"].insert().values(
                id=rule_id,
                rule_code="inactivity_1h",
                description="Inactivity rule",
                is_active=True,
                threshold_minutes=60,
                reliability_delta=-10,
                config_json={"revokes_assignment": True, "reopens_order": True, "flags_admin_visibility": True},
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.commit()

    rule_store = SqlAlchemyPenaltyRuleStore(session_factory)
    penalty_event_store = SqlAlchemyPenaltyEventStore()
    rule = rule_store.get_single_active_inactivity_rule(None)
    assert rule.rule_code == "inactivity_1h"

    penalty_event = build_penalty_event_snapshot(
        penalty_rule_id=rule_id,
        order_id=order_id,
        master_profile_id=refs["master_profile_id"],
        order_assignment_id=assignment_id,
        rule_code=rule.rule_code,
        created_at=utc_now,
    )
    with uow_factory() as uow:
        penalty_event_store.add(uow, penalty_event)
        uow.commit()

    with uow_factory() as uow:
        found = penalty_event_store.find_existing(
            uow,
            rule_code=rule.rule_code,
            order_id=order_id,
            order_assignment_id=assignment_id,
        )
        waived = penalty_event_store.waive(
            uow,
            penalty_event_id=penalty_event.id,
            waived_at=utc_now,
            waive_reason="integration-test",
        )
        uow.commit()

    assert found is not None
    assert found.id == penalty_event.id
    assert waived.waive_reason == "integration-test"


@pytest.mark.integration
def test_inactivity_target_reader_lists_overdue_assignment(session_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    order_id = __import__("uuid").uuid4()
    assignment_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=refs["master_profile_id"],
                status=OrderStatus.ASSIGNED,
                description="Overdue assignment",
                next_master_action_due_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.execute(
            tables["order_assignments"].insert().values(
                id=assignment_id,
                order_id=order_id,
                master_profile_id=refs["master_profile_id"],
                status=OrderAssignmentStatus.ACTIVE,
                assigned_at=utc_now,
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.commit()

    reader = SqlAlchemyInactivityPenaltyTargetReader(session_factory)
    targets = reader.list_due_targets(None, due_before=utc_now, limit=10)

    assert len(targets) == 1
    assert targets[0].order_id == order_id
    assert targets[0].assignment_id == assignment_id
