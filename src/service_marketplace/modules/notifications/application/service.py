"""Notifications outbox execution service."""

from __future__ import annotations

from service_marketplace.common.clock import Clock, SystemClock
from service_marketplace.modules.notifications.application.dto import (
    ProcessOutboundEventsCommand,
    ProcessOutboundEventsResult,
)
from service_marketplace.modules.notifications.application.ports import (
    AuditPort,
    DeliveryQueryPort,
    NotificationsUnitOfWorkFactory,
    OutboundEventStorePort,
    TelegramSenderPort,
)
from service_marketplace.modules.notifications.domain.errors import NotificationChannelNotSupportedError, NotificationError
from service_marketplace.modules.notifications.domain.retry_policy import build_retry_decision


class NotificationsService:
    def __init__(
        self,
        *,
        outbound_store: OutboundEventStorePort,
        delivery_query: DeliveryQueryPort,
        telegram_sender: TelegramSenderPort,
        audit: AuditPort,
        uow_factory: NotificationsUnitOfWorkFactory,
        clock: Clock | None = None,
        max_attempts: int = 5,
        retry_base_delay_seconds: int = 60,
    ) -> None:
        self._outbound_store = outbound_store
        self._delivery_query = delivery_query
        self._telegram_sender = telegram_sender
        self._audit = audit
        self._uow_factory = uow_factory
        self._clock = clock or SystemClock()
        self._max_attempts = max_attempts
        self._retry_base_delay_seconds = retry_base_delay_seconds

    def process_outbound_events(self, command: ProcessOutboundEventsCommand) -> ProcessOutboundEventsResult:
        available_before = command.available_before or self._clock.now()
        claimed_events = self._claim_due_events(available_before=available_before, batch_size=command.batch_size)
        sent_count = 0
        retried_count = 0
        failed_count = 0
        for event in claimed_events:
            try:
                instruction = self._delivery_query.build_delivery(event)
                if instruction.channel != "telegram":
                    raise NotificationChannelNotSupportedError(
                        f"Unsupported outbound channel for Phase 6: {instruction.channel}"
                    )
                self._telegram_sender.send(instruction)
            except NotificationError as error:
                if self._mark_failed(event.id, str(error), event.attempt_count):
                    failed_count += 1
                continue
            except Exception as error:
                decision = build_retry_decision(
                    current_attempt_count=event.attempt_count,
                    failed_at=self._clock.now(),
                    max_attempts=self._max_attempts,
                    base_delay_seconds=self._retry_base_delay_seconds,
                )
                if decision.should_retry and decision.next_available_at is not None:
                    if self._schedule_retry(event.id, decision.next_available_at, str(error), decision.attempt_count):
                        retried_count += 1
                else:
                    if self._mark_failed(event.id, str(error), decision.attempt_count):
                        failed_count += 1
                continue
            if self._mark_sent(event.id, event.attempt_count):
                sent_count += 1
        return ProcessOutboundEventsResult(
            claimed_count=len(claimed_events),
            sent_count=sent_count,
            retried_count=retried_count,
            failed_count=failed_count,
        )

    def _claim_due_events(self, *, available_before, batch_size: int):
        with self._uow_factory() as uow:
            events = self._outbound_store.claim_due_batch(
                uow,
                available_before=available_before,
                batch_size=batch_size,
                lease_seconds=max(30, self._retry_base_delay_seconds),
            )
            uow.commit()
            return events

    def _mark_sent(self, event_id, attempt_count: int) -> bool:
        with self._uow_factory() as uow:
            sent_at = self._clock.now()
            changed = self._outbound_store.mark_sent(
                uow,
                event_id=event_id,
                sent_at=sent_at,
                attempt_count=attempt_count,
            )
            if changed:
                self._audit.write(
                    uow,
                    event_name="outbound_event.sent",
                    aggregate_type="outbound_event",
                    aggregate_id=event_id,
                    actor_type="system",
                    actor_ref="phase6.outbox",
                    payload=None,
                )
            uow.commit()
            return changed

    def _schedule_retry(self, event_id, available_at, error_text: str, attempt_count: int) -> bool:
        with self._uow_factory() as uow:
            changed = self._outbound_store.schedule_retry(
                uow,
                event_id=event_id,
                available_at=available_at,
                error_text=error_text,
                attempt_count=attempt_count,
            )
            if changed:
                self._audit.write(
                    uow,
                    event_name="outbound_event.retry_scheduled",
                    aggregate_type="outbound_event",
                    aggregate_id=event_id,
                    actor_type="system",
                    actor_ref="phase6.outbox",
                    payload={"error": error_text},
                )
            uow.commit()
            return changed

    def _mark_failed(self, event_id, error_text: str, attempt_count: int) -> bool:
        with self._uow_factory() as uow:
            changed = self._outbound_store.mark_failed(
                uow,
                event_id=event_id,
                error_text=error_text,
                attempt_count=attempt_count,
            )
            if changed:
                self._audit.write(
                    uow,
                    event_name="outbound_event.failed",
                    aggregate_type="outbound_event",
                    aggregate_id=event_id,
                    actor_type="system",
                    actor_ref="phase6.outbox",
                    payload={"error": error_text},
                )
            uow.commit()
            return changed
