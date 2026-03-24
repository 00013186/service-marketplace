from __future__ import annotations

import pytest

from service_marketplace.modules.audit.queries.dto import AuditTimelineQuery
from service_marketplace.modules.audit.queries.timeline_query import SqlAlchemyAuditTimelineQuery


@pytest.mark.integration
def test_audit_timeline_query_filters_by_aggregate_and_actor(session_factory, tables, utc_now):
    aggregate_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["audit_events"].insert(),
            [
                {
                    "id": __import__("uuid").uuid4(),
                    "event_name": "order_force_canceled",
                    "aggregate_type": "order",
                    "aggregate_id": aggregate_id,
                    "actor_type": "admin",
                    "actor_ref": "admin-1",
                    "payload_json": {"reason": "ops"},
                    "created_at": utc_now,
                },
                {
                    "id": __import__("uuid").uuid4(),
                    "event_name": "master.lifecycle_changed",
                    "aggregate_type": "master_profile",
                    "aggregate_id": __import__("uuid").uuid4(),
                    "actor_type": "admin",
                    "actor_ref": "admin-2",
                    "payload_json": None,
                    "created_at": utc_now,
                },
            ],
        )
        session.commit()

    query = SqlAlchemyAuditTimelineQuery(session_factory)
    result = query.query_timeline(
        AuditTimelineQuery(
            aggregate_type="order",
            aggregate_id=aggregate_id,
            actor_type="admin",
            actor_ref="admin-1",
            limit=10,
        )
    )

    assert len(result.entries) == 1
    assert result.entries[0].event_name == "order_force_canceled"
    assert result.entries[0].payload["reason"] == "ops"
