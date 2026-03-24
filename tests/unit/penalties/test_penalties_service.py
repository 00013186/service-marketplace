from __future__ import annotations

from datetime import timedelta

from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.penalties.application.dto import ApplyInactivityPenaltyCommand, ProcessDueInactivityPenaltiesCommand
from service_marketplace.modules.penalties.application.service import PenaltiesService
from tests.support.assertions import assert_outbound_enqueued_once, assert_single_audit_event
from tests.support.builders import build_assignment_snapshot, build_due_inactivity_target, build_order_snapshot, build_penalty_event_snapshot, build_penalty_rule_snapshot
from tests.support.fakes import FakeInactivityTargetReader, FakePenaltyEventStore, FakePenaltyRuleStore, FakeUnitOfWorkFactory, RecordingAuditPort, RecordingDispatchPublicService, RecordingOrdersPublicService, RecordingOutboundPort, RecordingReliabilityService


def build_service(fake_clock, *, order, assignment, rules=(), events=(), targets=()):
    audit = RecordingAuditPort()
    outbound = RecordingOutboundPort()
    reliability = RecordingReliabilityService()
    dispatch = RecordingDispatchPublicService(active_assignment=assignment, order=order)
    service = PenaltiesService(
        rule_store=FakePenaltyRuleStore(tuple(rules)),
        penalty_event_store=FakePenaltyEventStore(tuple(events)),
        inactivity_target_reader=FakeInactivityTargetReader(tuple(targets)),
        orders_service=RecordingOrdersPublicService((order,)),
        dispatch_service=dispatch,
        reliability_service=reliability,
        audit=audit,
        outbound_events=outbound,
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )
    return service, dispatch, reliability, audit, outbound


def test_apply_inactivity_penalty_revokes_assignment_and_records_side_effects(fake_clock):
    master_id = __import__("uuid").uuid4()
    order = build_order_snapshot(
        status=OrderStatus.ASSIGNED,
        assigned_master_profile_id=master_id,
        next_master_action_due_at=fake_clock.now() - timedelta(minutes=1),
    )
    assignment = build_assignment_snapshot(order_id=order.id, master_profile_id=master_id)
    rule = build_penalty_rule_snapshot()
    service, dispatch, reliability, audit, outbound = build_service(
        fake_clock,
        order=order,
        assignment=assignment,
        rules=(rule,),
    )

    result = service.apply_inactivity_penalty(
        ApplyInactivityPenaltyCommand(
            order_id=order.id,
            assignment_id=assignment.id,
            applied_at=fake_clock.now(),
            actor_ref="worker-1",
        )
    )

    assert result.penalty_event.order_assignment_id == assignment.id
    assert result.revocation_result is not None
    assert result.revocation_result.assignment.status.value == "revoked"
    assert dispatch.revoke_calls[0].reason == "revoked_inactivity"
    assert reliability.commands[0].delta == rule.reliability_delta
    event = assert_single_audit_event(audit, event_name="penalty.inactivity_applied")
    assert event["aggregate_id"] == result.penalty_event.id
    assert_outbound_enqueued_once(outbound, event_type="penalty.inactivity_applied")


def test_process_due_inactivity_penalties_skips_duplicate_penalty(fake_clock):
    master_id = __import__("uuid").uuid4()
    order = build_order_snapshot(
        status=OrderStatus.ASSIGNED,
        assigned_master_profile_id=master_id,
        next_master_action_due_at=fake_clock.now() - timedelta(minutes=1),
    )
    assignment = build_assignment_snapshot(order_id=order.id, master_profile_id=master_id)
    rule = build_penalty_rule_snapshot(rule_code="inactivity_1h")
    existing_event = build_penalty_event_snapshot(
        order_id=order.id,
        master_profile_id=master_id,
        order_assignment_id=assignment.id,
        rule_code=rule.rule_code,
    )
    target = build_due_inactivity_target(
        order_id=order.id,
        assignment_id=assignment.id,
        master_profile_id=master_id,
        next_master_action_due_at=fake_clock.now() - timedelta(minutes=1),
    )
    service, dispatch, reliability, audit, outbound = build_service(
        fake_clock,
        order=order,
        assignment=assignment,
        rules=(rule,),
        events=(existing_event,),
        targets=(target,),
    )

    result = service.process_due_inactivity_penalties(
        ProcessDueInactivityPenaltiesCommand(processed_at=fake_clock.now(), actor_ref="worker-1")
    )

    assert result.scanned_targets == 1
    assert result.applied_count == 0
    assert result.skipped_count == 1
    assert dispatch.revoke_calls == []
    assert reliability.commands == []
    assert audit.events == []
    assert outbound.events == []
