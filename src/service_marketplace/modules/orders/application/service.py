"""Orders application service foundation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from uuid import uuid4

from service_marketplace.common.clock import Clock
from service_marketplace.common.errors import ValidationError
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.orders.application.dto import (
    AssignMasterCommand,
    CancelOrderCommand,
    CompleteOrderCommand,
    CreateOrderCommand,
    ExpireOrderCommand,
    ForceCancelOrderCommand,
    ForceReopenOrderCommand,
    OpenOrderForOffersCommand,
    OrderEventRecord,
    OrderSnapshot,
    RecordMasterActivityCommand,
    ReopenAfterRevocationCommand,
    RequestClientConfirmationCommand,
    StartInProgressCommand,
)
from service_marketplace.modules.orders.application.ports import (
    AuditPort,
    CatalogValidationPort,
    OrderEventWriterPort,
    OrdersUnitOfWorkFactory,
    OrderStorePort,
    OutboundEventPort,
)
from service_marketplace.modules.orders.domain.admin_override_policy import (
    assert_force_cancel_allowed,
    assert_force_reopen_allowed,
)
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.orders.domain.errors import OrderMasterMismatchError, OrderNotFoundError
from service_marketplace.modules.orders.domain.state_machine import assert_transition_allowed


class OrdersService:
    def __init__(
        self,
        *,
        order_store: OrderStorePort,
        order_event_writer: OrderEventWriterPort,
        catalog_validation: CatalogValidationPort,
        audit_port: AuditPort,
        outbound_event_port: OutboundEventPort,
        uow_factory: OrdersUnitOfWorkFactory,
        clock: Clock,
    ) -> None:
        self._order_store = order_store
        self._order_event_writer = order_event_writer
        self._catalog_validation = catalog_validation
        self._audit_port = audit_port
        self._outbound_event_port = outbound_event_port
        self._uow_factory = uow_factory
        self._clock = clock

    def get_order(
        self,
        order_id,
        *,
        for_update: bool = False,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        order = self._order_store.get(uow, order_id, for_update=for_update)
        if order is None:
            raise OrderNotFoundError(f"Order not found: {order_id}")
        return order

    def create_order(self, command: CreateOrderCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        if not command.description.strip():
            raise ValidationError("Order description must not be empty.")

        self._catalog_validation.ensure_category_exists(command.service_category_id)
        self._catalog_validation.ensure_service_area_exists(command.service_area_id)

        now = self._clock.now()
        order = OrderSnapshot(
            id=uuid4(),
            client_profile_id=command.client_profile_id,
            service_category_id=command.service_category_id,
            service_area_id=command.service_area_id,
            status=OrderStatus.SUBMITTED,
            description=command.description.strip(),
            budget_note=command.budget_note,
            address_text=command.address_text,
            created_at=now,
            updated_at=now,
        )

        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            self._order_store.add(active_uow, order)
            self._append_event(
                active_uow,
                OrderEventRecord(
                    order_id=order.id,
                    event_type="order_submitted",
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    payload=command.event_payload,
                    occurred_at=now,
                ),
            )
            self._write_audit(
                active_uow,
                event_name="order_submitted",
                order=order,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return order

        return self._run_in_uow(operation, uow=uow)

    def open_for_offers(
        self,
        command: OpenOrderForOffersCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.OPEN_FOR_OFFERS,
            occurred_at=self._clock.now(),
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_opened_for_offers",
            payload=command.event_payload,
            uow=uow,
        )

    def assign_master(self, command: AssignMasterCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.ASSIGNED,
            occurred_at=command.assigned_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_assigned",
            payload=command.event_payload,
            assigned_master_profile_id=command.master_profile_id,
            last_meaningful_master_action_at=command.assigned_at,
            next_master_action_due_at=command.next_master_action_due_at,
            uow=uow,
        )

    def record_master_activity(
        self,
        command: RecordMasterActivityCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            order = self.get_order(command.order_id, for_update=True, uow=active_uow)
            self._assert_assigned_master(order, command.master_profile_id)
            updated_order = replace(
                order,
                last_meaningful_master_action_at=command.acted_at,
                next_master_action_due_at=command.next_master_action_due_at,
                updated_at=command.acted_at,
            )
            self._order_store.save(active_uow, updated_order)
            self._append_event(
                active_uow,
                OrderEventRecord(
                    order_id=updated_order.id,
                    event_type=command.activity_type,
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    payload=command.event_payload,
                    occurred_at=command.acted_at,
                ),
            )
            self._write_audit(
                active_uow,
                event_name=command.activity_type,
                order=updated_order,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return updated_order

        return self._run_in_uow(operation, uow=uow)

    def mark_in_progress(self, command: StartInProgressCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        return self._transition_from_assigned_master(
            order_id=command.order_id,
            master_profile_id=command.master_profile_id,
            target_status=OrderStatus.IN_PROGRESS,
            occurred_at=command.acted_at,
            next_master_action_due_at=command.next_master_action_due_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_in_progress",
            payload=command.event_payload,
            uow=uow,
        )

    def mark_waiting_client_confirmation(
        self,
        command: RequestClientConfirmationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        return self._transition_from_assigned_master(
            order_id=command.order_id,
            master_profile_id=command.master_profile_id,
            target_status=OrderStatus.WAITING_CLIENT_CONFIRMATION,
            occurred_at=command.acted_at,
            next_master_action_due_at=command.next_master_action_due_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_waiting_client_confirmation",
            payload=command.event_payload,
            uow=uow,
        )

    def complete_order(self, command: CompleteOrderCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.COMPLETED,
            occurred_at=command.completed_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_completed",
            payload=command.event_payload,
            completed_at=command.completed_at,
            uow=uow,
        )

    def expire_order(self, command: ExpireOrderCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.EXPIRED,
            occurred_at=command.expired_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_expired",
            payload=command.event_payload,
            clear_deadlines=True,
            uow=uow,
        )

    def reopen_after_assignment_revocation(
        self,
        command: ReopenAfterRevocationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.OPEN_FOR_OFFERS,
            occurred_at=command.reopened_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_reopened_after_assignment_revocation",
            payload=command.event_payload,
            assigned_master_profile_id=None,
            clear_deadlines=True,
            uow=uow,
        )

    def cancel_order(self, command: CancelOrderCommand, *, uow: UnitOfWork | None = None) -> OrderSnapshot:
        payload = {"reason": command.reason}
        if command.event_payload:
            payload = {**payload, **dict(command.event_payload)}
        return self._transition_order(
            order_id=command.order_id,
            target_status=OrderStatus.CANCELED,
            occurred_at=command.canceled_at,
            actor_type=command.actor_type,
            actor_ref=command.actor_ref,
            event_type="order_canceled",
            payload=payload,
            canceled_at=command.canceled_at,
            uow=uow,
        )

    def force_cancel_order(
        self,
        command: ForceCancelOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            order = self.get_order(command.order_id, for_update=True, uow=active_uow)
            assert_force_cancel_allowed(order.status)
            payload = {"reason": command.reason}
            if command.event_payload:
                payload.update(dict(command.event_payload))
            updated_order = replace(
                order,
                status=OrderStatus.CANCELED,
                assigned_master_profile_id=None,
                last_meaningful_master_action_at=None,
                next_master_action_due_at=None,
                canceled_at=command.canceled_at,
                updated_at=command.canceled_at,
            )
            self._order_store.save(active_uow, updated_order)
            self._append_event(
                active_uow,
                OrderEventRecord(
                    order_id=updated_order.id,
                    event_type="order_force_canceled",
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    payload=payload,
                    occurred_at=command.canceled_at,
                ),
            )
            self._write_audit(
                active_uow,
                event_name="order_force_canceled",
                order=updated_order,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=payload,
            )
            return updated_order

        return self._run_in_uow(operation, uow=uow)

    def force_reopen_order(
        self,
        command: ForceReopenOrderCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> OrderSnapshot:
        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            order = self.get_order(command.order_id, for_update=True, uow=active_uow)
            assert_force_reopen_allowed(order.status)
            payload = dict(command.event_payload or {})
            updated_order = replace(
                order,
                status=OrderStatus.OPEN_FOR_OFFERS,
                assigned_master_profile_id=None,
                last_meaningful_master_action_at=None,
                next_master_action_due_at=None,
                canceled_at=None,
                updated_at=command.reopened_at,
            )
            self._order_store.save(active_uow, updated_order)
            self._append_event(
                active_uow,
                OrderEventRecord(
                    order_id=updated_order.id,
                    event_type="order_force_reopened",
                    actor_type=command.actor_type,
                    actor_ref=command.actor_ref,
                    payload=payload,
                    occurred_at=command.reopened_at,
                ),
            )
            self._write_audit(
                active_uow,
                event_name="order_force_reopened",
                order=updated_order,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=payload,
            )
            return updated_order

        return self._run_in_uow(operation, uow=uow)

    def _transition_from_assigned_master(
        self,
        *,
        order_id,
        master_profile_id,
        target_status: OrderStatus,
        occurred_at: datetime,
        next_master_action_due_at: datetime,
        actor_type: str,
        actor_ref: str | None,
        event_type: str,
        payload,
        uow: UnitOfWork | None,
    ) -> OrderSnapshot:
        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            order = self.get_order(order_id, for_update=True, uow=active_uow)
            self._assert_assigned_master(order, master_profile_id)
            return self._transition_order(
                order_id=order_id,
                target_status=target_status,
                occurred_at=occurred_at,
                actor_type=actor_type,
                actor_ref=actor_ref,
                event_type=event_type,
                payload=payload,
                last_meaningful_master_action_at=occurred_at,
                next_master_action_due_at=next_master_action_due_at,
                uow=active_uow,
            )

        return self._run_in_uow(operation, uow=uow)

    def _transition_order(
        self,
        *,
        order_id,
        target_status: OrderStatus,
        occurred_at: datetime,
        actor_type: str,
        actor_ref: str | None,
        event_type: str,
        payload,
        assigned_master_profile_id=None,
        last_meaningful_master_action_at=None,
        next_master_action_due_at=None,
        completed_at=None,
        canceled_at=None,
        clear_deadlines: bool = False,
        uow: UnitOfWork | None,
    ) -> OrderSnapshot:
        def operation(active_uow: UnitOfWork) -> OrderSnapshot:
            order = self.get_order(order_id, for_update=True, uow=active_uow)
            assert_transition_allowed(order.status, target_status)

            updated_order = replace(
                order,
                status=target_status,
                assigned_master_profile_id=assigned_master_profile_id
                if assigned_master_profile_id is not None or clear_deadlines
                else order.assigned_master_profile_id,
                last_meaningful_master_action_at=None if clear_deadlines else last_meaningful_master_action_at,
                next_master_action_due_at=None if clear_deadlines else next_master_action_due_at,
                completed_at=completed_at,
                canceled_at=canceled_at,
                updated_at=occurred_at,
            )
            self._order_store.save(active_uow, updated_order)
            self._append_event(
                active_uow,
                OrderEventRecord(
                    order_id=updated_order.id,
                    event_type=event_type,
                    actor_type=actor_type,
                    actor_ref=actor_ref,
                    payload=payload,
                    occurred_at=occurred_at,
                ),
            )
            self._write_audit(
                active_uow,
                event_name=event_type,
                order=updated_order,
                actor_type=actor_type,
                actor_ref=actor_ref,
                payload=payload,
            )
            return updated_order

        return self._run_in_uow(operation, uow=uow)

    def _run_in_uow(self, operation: Callable[[UnitOfWork], OrderSnapshot], *, uow: UnitOfWork | None) -> OrderSnapshot:
        if uow is not None:
            return operation(uow)

        with self._uow_factory() as active_uow:
            try:
                result = operation(active_uow)
            except Exception:
                active_uow.rollback()
                raise
            active_uow.commit()
            return result

    def _append_event(self, uow: UnitOfWork, event: OrderEventRecord) -> None:
        self._order_event_writer.append(uow, event)

    def _write_audit(
        self,
        uow: UnitOfWork,
        *,
        event_name: str,
        order: OrderSnapshot,
        actor_type: str,
        actor_ref: str | None,
        payload,
    ) -> None:
        self._audit_port.write(
            uow,
            event_name=event_name,
            aggregate_type="order",
            aggregate_id=order.id,
            actor_type=actor_type,
            actor_ref=actor_ref,
            payload=payload,
        )

    @staticmethod
    def _assert_assigned_master(order: OrderSnapshot, master_profile_id) -> None:
        if order.assigned_master_profile_id != master_profile_id:
            raise OrderMasterMismatchError(
                f"Master {master_profile_id} is not assigned to order {order.id}."
            )
