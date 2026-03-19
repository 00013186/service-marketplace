"""Fulfillment application service foundation."""

from __future__ import annotations

from collections.abc import Callable

from service_marketplace.common.clock import Clock
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.fulfillment.application.dto import (
    FulfillmentActionResult,
    RecordMasterActionCommand,
    RequestClientConfirmationCommand,
)
from service_marketplace.modules.fulfillment.application.ports import (
    AuditPort,
    DispatchServicePort,
    FulfillmentUnitOfWorkFactory,
    OrdersServicePort,
    OutboundEventPort,
)
from service_marketplace.modules.fulfillment.domain.enums import MeaningfulMasterAction
from service_marketplace.modules.fulfillment.domain.errors import AssignmentMismatchError
from service_marketplace.modules.fulfillment.domain.rules import resolve_action_effect
from service_marketplace.modules.orders.public import (
    RecordMasterActivityCommand,
    RequestClientConfirmationCommand as OrdersRequestClientConfirmationCommand,
    StartInProgressCommand,
)


class FulfillmentService:
    def __init__(
        self,
        *,
        orders_service: OrdersServicePort,
        dispatch_service: DispatchServicePort,
        audit_port: AuditPort,
        outbound_event_port: OutboundEventPort,
        uow_factory: FulfillmentUnitOfWorkFactory,
        clock: Clock,
    ) -> None:
        self._orders_service = orders_service
        self._dispatch_service = dispatch_service
        self._audit_port = audit_port
        self._outbound_event_port = outbound_event_port
        self._uow_factory = uow_factory
        self._clock = clock

    def record_master_action(
        self,
        command: RecordMasterActionCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> FulfillmentActionResult:
        def operation(active_uow: UnitOfWork) -> FulfillmentActionResult:
            assignment = self._dispatch_service.get_active_assignment(
                command.order_id,
                for_update=True,
                uow=active_uow,
            )
            if assignment is None or assignment.master_profile_id != command.master_profile_id:
                raise AssignmentMismatchError(
                    f"Master {command.master_profile_id} does not own the active assignment for order {command.order_id}."
                )

            order = self._orders_service.get_order(
                command.order_id,
                for_update=True,
                uow=active_uow,
            )
            effect = resolve_action_effect(order.status, command.action)

            if effect.target_status is None:
                updated_order = self._orders_service.record_master_activity(
                    RecordMasterActivityCommand(
                        order_id=command.order_id,
                        master_profile_id=command.master_profile_id,
                        activity_type=command.action.value,
                        acted_at=command.acted_at,
                        next_master_action_due_at=command.next_master_action_due_at,
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    ),
                    uow=active_uow,
                )
            elif effect.target_status.value == "in_progress":
                updated_order = self._orders_service.mark_in_progress(
                    StartInProgressCommand(
                        order_id=command.order_id,
                        master_profile_id=command.master_profile_id,
                        acted_at=command.acted_at,
                        next_master_action_due_at=command.next_master_action_due_at,
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    ),
                    uow=active_uow,
                )
            else:
                updated_order = self._orders_service.mark_waiting_client_confirmation(
                    OrdersRequestClientConfirmationCommand(
                        order_id=command.order_id,
                        master_profile_id=command.master_profile_id,
                        acted_at=command.acted_at,
                        next_master_action_due_at=command.next_master_action_due_at,
                        actor_type=command.actor_type,
                        actor_ref=command.actor_ref,
                        event_payload=command.event_payload,
                    ),
                    uow=active_uow,
                )

            self._audit_port.write(
                active_uow,
                event_name=command.action.value,
                aggregate_type="fulfillment",
                aggregate_id=command.order_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return FulfillmentActionResult(
                order=updated_order,
                action=command.action,
                status_changed=effect.target_status is not None,
            )

        return self._run_in_uow(operation, uow=uow)

    def request_client_confirmation(
        self,
        command: RequestClientConfirmationCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> FulfillmentActionResult:
        return self.record_master_action(
            RecordMasterActionCommand(
                order_id=command.order_id,
                master_profile_id=command.master_profile_id,
                action=MeaningfulMasterAction.WAITING_CLIENT_CONFIRMATION,
                acted_at=command.acted_at,
                next_master_action_due_at=command.next_master_action_due_at,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                event_payload=command.event_payload,
            ),
            uow=uow,
        )

    def _run_in_uow(self, operation: Callable[[UnitOfWork], FulfillmentActionResult], *, uow: UnitOfWork | None):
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
