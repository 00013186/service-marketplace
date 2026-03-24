from __future__ import annotations

import pytest

from service_marketplace.modules.penalties.application.dto import WaivePenaltyCommand
from service_marketplace.modules.penalties.application.service import PenaltiesService
from service_marketplace.modules.penalties.domain.errors import PenaltyAlreadyWaivedError
from tests.support.assertions import assert_single_audit_event
from tests.support.builders import build_order_snapshot, build_penalty_event_snapshot, build_penalty_rule_snapshot
from tests.support.fakes import FakeInactivityTargetReader, FakePenaltyEventStore, FakePenaltyRuleStore, FakeUnitOfWorkFactory, RecordingAuditPort, RecordingDispatchPublicService, RecordingOrdersPublicService, RecordingOutboundPort, RecordingReliabilityService


def build_service(fake_clock, *, penalty_event):
    audit = RecordingAuditPort()
    reliability = RecordingReliabilityService()
    order = build_order_snapshot()
    service = PenaltiesService(
        rule_store=FakePenaltyRuleStore((build_penalty_rule_snapshot(rule_code=penalty_event.rule_code),)),
        penalty_event_store=FakePenaltyEventStore((penalty_event,)),
        inactivity_target_reader=FakeInactivityTargetReader(),
        orders_service=RecordingOrdersPublicService((order,)),
        dispatch_service=RecordingDispatchPublicService(order=order),
        reliability_service=reliability,
        audit=audit,
        outbound_events=RecordingOutboundPort(),
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )
    return service, reliability, audit


def test_waive_penalty_reverses_reliability_delta_and_audits(fake_clock):
    penalty_event = build_penalty_event_snapshot(rule_snapshot_json={"reliability_delta": -12})
    service, reliability, audit = build_service(fake_clock, penalty_event=penalty_event)

    result = service.waive_penalty(
        WaivePenaltyCommand(
            penalty_event_id=penalty_event.id,
            waived_at=fake_clock.now(),
            reason="admin_cleanup",
            actor_ref="admin-1",
        )
    )

    assert result.penalty_event.waived_at == fake_clock.now()
    assert result.penalty_event.waive_reason == "admin_cleanup"
    assert reliability.commands[0].delta == 12
    event = assert_single_audit_event(audit, event_name="penalty.waived")
    assert event["payload"]["reason"] == "admin_cleanup"


def test_waive_penalty_rejects_already_waived(fake_clock):
    penalty_event = build_penalty_event_snapshot(waived_at=fake_clock.now(), waive_reason="done")
    service, reliability, audit = build_service(fake_clock, penalty_event=penalty_event)

    with pytest.raises(PenaltyAlreadyWaivedError):
        service.waive_penalty(
            WaivePenaltyCommand(
                penalty_event_id=penalty_event.id,
                waived_at=fake_clock.now(),
                reason="duplicate",
                actor_ref="admin-1",
            )
        )

    assert reliability.commands == []
    assert audit.events == []
