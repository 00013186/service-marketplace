from __future__ import annotations

from service_marketplace.modules.notifications.application.dto import ProcessOutboundEventsCommand
from service_marketplace.modules.notifications.application.service import NotificationsService
from service_marketplace.modules.notifications.domain.errors import UnsupportedOutboundEventError
from tests.support.assertions import assert_single_audit_event
from tests.support.builders import build_outbound_event_snapshot
from tests.support.fakes import FakeDeliveryQuery, FakeOutboundEventStore, FakeTelegramSender, FakeUnitOfWorkFactory, RecordingAuditPort


def build_service(fake_clock, *, events, delivery_query=None, sender=None):
    audit = RecordingAuditPort()
    store = FakeOutboundEventStore(tuple(events))
    service = NotificationsService(
        outbound_store=store,
        delivery_query=delivery_query or FakeDeliveryQuery(),
        telegram_sender=sender or FakeTelegramSender(),
        audit=audit,
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
        max_attempts=3,
        retry_base_delay_seconds=60,
    )
    return service, store, audit


def test_process_outbound_events_marks_supported_event_sent(fake_clock):
    event = build_outbound_event_snapshot(available_at=fake_clock.now())
    sender = FakeTelegramSender()
    service, store, audit = build_service(fake_clock, events=(event,), sender=sender)

    result = service.process_outbound_events(ProcessOutboundEventsCommand(available_before=fake_clock.now(), batch_size=10))

    assert result.claimed_count == 1
    assert result.sent_count == 1
    assert store.sent_ids == [event.id]
    assert sender.sent[0].outbound_event_id == event.id
    assert_single_audit_event(audit, event_name="outbound_event.sent")


def test_process_outbound_events_marks_unsupported_event_failed(fake_clock):
    event = build_outbound_event_snapshot(available_at=fake_clock.now())
    service, store, audit = build_service(
        fake_clock,
        events=(event,),
        delivery_query=FakeDeliveryQuery(error=UnsupportedOutboundEventError("unsupported")),
    )

    result = service.process_outbound_events(ProcessOutboundEventsCommand(available_before=fake_clock.now()))

    assert result.failed_count == 1
    assert store.failed_ids == [event.id]
    failed_event = store.events[event.id]
    assert failed_event.last_error == "unsupported"
    assert_single_audit_event(audit, event_name="outbound_event.failed")


def test_process_outbound_events_schedules_retry_for_unexpected_sender_error(fake_clock):
    event = build_outbound_event_snapshot(available_at=fake_clock.now())
    service, store, audit = build_service(
        fake_clock,
        events=(event,),
        sender=FakeTelegramSender(error=RuntimeError("boom")),
    )

    result = service.process_outbound_events(ProcessOutboundEventsCommand(available_before=fake_clock.now()))

    assert result.retried_count == 1
    assert store.retried_ids == [event.id]
    retried_event = store.events[event.id]
    assert retried_event.last_error == "boom"
    assert retried_event.available_at > fake_clock.now()
    assert_single_audit_event(audit, event_name="outbound_event.retry_scheduled")
