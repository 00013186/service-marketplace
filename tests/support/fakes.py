from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from service_marketplace.common.errors import ValidationError
from service_marketplace.modules.dispatch.application.dto import (
    AssignmentCreation,
    DispatchBatchResult,
    DueOfferBatchSnapshot,
    OrderAssignmentSnapshot,
    OrderOfferSnapshot,
    OfferCreation,
    RevokeAssignmentResult,
)
from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus
from service_marketplace.modules.masters.application.dto import MasterLifecycleMutationResult, MasterProfileSnapshot
from service_marketplace.modules.notifications.application.dto import NotificationDeliveryInstruction, OutboundEventSnapshot
from service_marketplace.modules.notifications.domain.enums import OutboundEventStatus
from service_marketplace.modules.orders.application.dto import OrderEventRecord, OrderSnapshot
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.penalties.application.dto import DueInactivityTargetSnapshot, PenaltyEventSnapshot, PenaltyRuleSnapshot
from service_marketplace.modules.reliability.application.dto import ApplyReliabilityDeltaCommand
from service_marketplace.modules.reviews.application.dto import (
    PublicRatingAggregateResult,
    ReviewHistorySnapshot,
    ReviewModerationResult,
    ReviewMutationResult,
    ReviewSnapshot,
)


class FakeClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def now(self) -> datetime:
        return self.current

    def set(self, value: datetime) -> None:
        self.current = value


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.commit_count = 0
        self.rollback_count = 0
        self.closed = False

    def __enter__(self) -> "FakeUnitOfWork":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.closed = True
        return None

    def commit(self) -> None:
        self.commit_count += 1

    def rollback(self) -> None:
        self.rollback_count += 1


class FakeUnitOfWorkFactory:
    def __init__(self) -> None:
        self.instances: list[FakeUnitOfWork] = []

    def __call__(self) -> FakeUnitOfWork:
        uow = FakeUnitOfWork()
        self.instances.append(uow)
        return uow


class RecordingAuditPort:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def write(self, uow, **kwargs) -> None:
        self.events.append(dict(kwargs))


class RecordingOutboundPort:
    def __init__(self) -> None:
        self.events: list[Any] = []

    def enqueue(self, uow, event: Any) -> None:
        self.events.append(event)


class FakeCatalogValidation:
    def __init__(self, *, category_ids: set[UUID] | None = None, service_area_ids: set[UUID] | None = None) -> None:
        self.category_ids = category_ids or set()
        self.service_area_ids = service_area_ids or set()

    def ensure_category_exists(self, service_category_id: UUID) -> None:
        if service_category_id not in self.category_ids:
            raise ValidationError(f"Unknown service category: {service_category_id}")

    def ensure_service_area_exists(self, service_area_id: UUID) -> None:
        if service_area_id not in self.service_area_ids:
            raise ValidationError(f"Unknown service area: {service_area_id}")


class FakeOrderStore:
    def __init__(self, initial: tuple[OrderSnapshot, ...] = ()) -> None:
        self.orders = {order.id: order for order in initial}

    def add(self, uow, order: OrderSnapshot) -> None:
        self.orders[order.id] = order

    def get(self, uow, order_id: UUID, *, for_update: bool = False) -> OrderSnapshot | None:
        return self.orders.get(order_id)

    def save(self, uow, order: OrderSnapshot) -> None:
        self.orders[order.id] = order


class FakeOrderEventWriter:
    def __init__(self) -> None:
        self.events: list[OrderEventRecord] = []

    def append(self, uow, event: OrderEventRecord) -> None:
        self.events.append(event)


class RecordingOrdersPublicService:
    def __init__(self, orders: tuple[OrderSnapshot, ...] = ()) -> None:
        self.orders = {order.id: order for order in orders}
        self.assign_calls: list[Any] = []
        self.reopen_calls: list[Any] = []
        self.expire_calls: list[Any] = []
        self.force_cancel_calls: list[Any] = []
        self.force_reopen_calls: list[Any] = []

    def get_order(self, order_id: UUID, *, for_update: bool = False, uow=None) -> OrderSnapshot:
        return self.orders[order_id]

    def assign_master(self, command, *, uow=None) -> OrderSnapshot:
        self.assign_calls.append(command)
        order = self.orders[command.order_id]
        updated = replace(
            order,
            status=OrderStatus.ASSIGNED,
            assigned_master_profile_id=command.master_profile_id,
            last_meaningful_master_action_at=command.assigned_at,
            next_master_action_due_at=command.next_master_action_due_at,
        )
        self.orders[command.order_id] = updated
        return updated

    def reopen_after_assignment_revocation(self, command, *, uow=None) -> OrderSnapshot:
        self.reopen_calls.append(command)
        order = self.orders[command.order_id]
        updated = replace(
            order,
            status=OrderStatus.OPEN_FOR_OFFERS,
            assigned_master_profile_id=None,
            last_meaningful_master_action_at=None,
            next_master_action_due_at=None,
        )
        self.orders[command.order_id] = updated
        return updated

    def expire_order(self, command, *, uow=None) -> OrderSnapshot:
        self.expire_calls.append(command)
        order = self.orders[command.order_id]
        updated = replace(order, status=OrderStatus.EXPIRED)
        self.orders[command.order_id] = updated
        return updated

    def force_cancel_order(self, command, *, uow=None) -> OrderSnapshot:
        self.force_cancel_calls.append(command)
        order = self.orders[command.order_id]
        updated = replace(
            order,
            status=OrderStatus.CANCELED,
            assigned_master_profile_id=None,
            next_master_action_due_at=None,
            last_meaningful_master_action_at=None,
        )
        self.orders[command.order_id] = updated
        return updated

    def force_reopen_order(self, command, *, uow=None) -> OrderSnapshot:
        self.force_reopen_calls.append(command)
        order = self.orders[command.order_id]
        updated = replace(
            order,
            status=OrderStatus.OPEN_FOR_OFFERS,
            assigned_master_profile_id=None,
            next_master_action_due_at=None,
            last_meaningful_master_action_at=None,
            canceled_at=None,
        )
        self.orders[command.order_id] = updated
        return updated


class FakeCandidateReader:
    def __init__(self, candidates: tuple[DispatchCandidate, ...] = ()) -> None:
        self.candidates = candidates

    def list_candidates(self, uow, *, service_category_id: UUID, service_area_id: UUID, excluded_master_ids: frozenset[UUID]):
        return tuple(candidate for candidate in self.candidates if candidate.master_profile_id not in excluded_master_ids)


class FakeOfferStore:
    def __init__(self, offers: tuple[OrderOfferSnapshot, ...] = ()) -> None:
        self.offers = {offer.id: offer for offer in offers}

    def list_master_ids_for_order(self, uow, order_id: UUID) -> frozenset[UUID]:
        return frozenset(offer.master_profile_id for offer in self.offers.values() if offer.order_id == order_id)

    def next_batch_no(self, uow, order_id: UUID) -> int:
        matching = [offer.dispatch_batch_no for offer in self.offers.values() if offer.order_id == order_id]
        return (max(matching) + 1) if matching else 1

    def create_offers(self, uow, offers) -> tuple[OrderOfferSnapshot, ...]:
        created: list[OrderOfferSnapshot] = []
        for offer in offers:
            snapshot = OrderOfferSnapshot(
                id=uuid4(),
                order_id=offer.order_id,
                master_profile_id=offer.master_profile_id,
                dispatch_batch_no=offer.dispatch_batch_no,
                status=offer.status,
                offered_at=offer.offered_at,
                expires_at=offer.expires_at,
            )
            self.offers[snapshot.id] = snapshot
            created.append(snapshot)
        return tuple(created)

    def get(self, uow, offer_id: UUID, *, for_update: bool = False) -> OrderOfferSnapshot | None:
        return self.offers.get(offer_id)

    def mark_accepted(self, uow, offer_id: UUID, *, responded_at: datetime) -> OrderOfferSnapshot:
        offer = self.offers[offer_id]
        updated = replace(offer, status=OrderOfferStatus.ACCEPTED, responded_at=responded_at)
        self.offers[offer_id] = updated
        return updated

    def close_other_open_offers(self, uow, *, order_id: UUID, winner_offer_id: UUID, closed_at: datetime, closed_status: OrderOfferStatus) -> None:
        for offer_id, offer in tuple(self.offers.items()):
            if offer.order_id == order_id and offer.id != winner_offer_id and offer.status == OrderOfferStatus.PENDING:
                self.offers[offer_id] = replace(offer, status=closed_status, responded_at=closed_at)

    def list_due_batches(self, uow, *, due_before: datetime, limit: int) -> tuple[DueOfferBatchSnapshot, ...]:
        seen: dict[tuple[UUID, int], datetime] = {}
        for offer in self.offers.values():
            if offer.status == OrderOfferStatus.PENDING and offer.expires_at <= due_before:
                key = (offer.order_id, offer.dispatch_batch_no)
                seen[key] = min(seen.get(key, offer.expires_at), offer.expires_at)
        rows = [DueOfferBatchSnapshot(order_id=order_id, dispatch_batch_no=batch_no, expires_at=expires_at) for (order_id, batch_no), expires_at in seen.items()]
        return tuple(sorted(rows, key=lambda item: (item.expires_at, str(item.order_id)))[:limit])

    def expire_due_batch(self, uow, *, order_id: UUID, dispatch_batch_no: int, due_before: datetime, expired_at: datetime) -> tuple[OrderOfferSnapshot, ...]:
        expired: list[OrderOfferSnapshot] = []
        for offer_id, offer in tuple(self.offers.items()):
            if offer.order_id == order_id and offer.dispatch_batch_no == dispatch_batch_no and offer.status == OrderOfferStatus.PENDING and offer.expires_at <= due_before:
                updated = replace(offer, status=OrderOfferStatus.EXPIRED, responded_at=expired_at)
                self.offers[offer_id] = updated
                expired.append(updated)
        return tuple(expired)


class FakeAssignmentStore:
    def __init__(self, assignments: tuple[OrderAssignmentSnapshot, ...] = ()) -> None:
        self.assignments = {assignment.id: assignment for assignment in assignments}

    def get_active_by_order(self, uow, order_id: UUID, *, for_update: bool = False) -> OrderAssignmentSnapshot | None:
        for assignment in self.assignments.values():
            if assignment.order_id == order_id and assignment.status == OrderAssignmentStatus.ACTIVE:
                return assignment
        return None

    def get_active_by_master(self, uow, master_profile_id: UUID, *, for_update: bool = False) -> OrderAssignmentSnapshot | None:
        for assignment in self.assignments.values():
            if assignment.master_profile_id == master_profile_id and assignment.status == OrderAssignmentStatus.ACTIVE:
                return assignment
        return None

    def create(self, uow, assignment: AssignmentCreation) -> OrderAssignmentSnapshot:
        snapshot = OrderAssignmentSnapshot(
            id=uuid4(),
            order_id=assignment.order_id,
            master_profile_id=assignment.master_profile_id,
            status=assignment.status,
            assigned_at=assignment.assigned_at,
        )
        self.assignments[snapshot.id] = snapshot
        return snapshot

    def revoke(self, uow, assignment_id: UUID, *, revoked_at: datetime, revoked_reason: str) -> OrderAssignmentSnapshot:
        assignment = self.assignments[assignment_id]
        updated = replace(
            assignment,
            status=OrderAssignmentStatus.REVOKED,
            closed_at=revoked_at,
            revoked_reason=revoked_reason,
        )
        self.assignments[assignment_id] = updated
        return updated


class FixedAssignmentDeadlinePort:
    def __init__(self, due_at: datetime) -> None:
        self.due_at = due_at
        self.call_count = 0

    def resolve_next_master_action_due_at(self, *, accepted_at: datetime, uow=None) -> datetime:
        self.call_count += 1
        return self.due_at


class FixedOfferExpiryPolicyPort:
    def __init__(self, expires_at: datetime) -> None:
        self.expires_at = expires_at
        self.call_count = 0

    def resolve_offer_expires_at(self, *, offered_at: datetime, uow=None) -> datetime:
        self.call_count += 1
        return self.expires_at


class RecordingDispatchPublicService:
    def __init__(self, *, active_assignment: OrderAssignmentSnapshot | None = None, order: OrderSnapshot | None = None) -> None:
        self.active_assignment = active_assignment
        self.order = order
        self.revoke_calls: list[Any] = []
        self.dispatch_next_batch_calls: list[Any] = []

    def get_active_assignment(self, order_id: UUID, *, for_update: bool = False, uow=None) -> OrderAssignmentSnapshot | None:
        if self.active_assignment is not None and self.active_assignment.order_id == order_id and self.active_assignment.status == OrderAssignmentStatus.ACTIVE:
            return self.active_assignment
        return None

    def revoke_assignment(self, command, *, uow=None) -> RevokeAssignmentResult:
        self.revoke_calls.append(command)
        revoked = replace(
            self.active_assignment,
            status=OrderAssignmentStatus.REVOKED,
            closed_at=command.revoked_at,
            revoked_reason=command.reason,
        )
        self.active_assignment = None
        return RevokeAssignmentResult(order=self.order, assignment=revoked)

    def dispatch_next_batch(self, command, *, uow=None) -> DispatchBatchResult:
        self.dispatch_next_batch_calls.append(command)
        return DispatchBatchResult(order_id=command.order_id, batch_no=1, selected_candidates=(), offers=())


class FakePenaltyRuleStore:
    def __init__(self, rules: tuple[PenaltyRuleSnapshot, ...] = ()) -> None:
        self.rules = {rule.rule_code: rule for rule in rules}

    def get_by_code(self, uow, rule_code: str) -> PenaltyRuleSnapshot | None:
        return self.rules.get(rule_code)

    def list_active_inactivity_rules(self, uow) -> tuple[PenaltyRuleSnapshot, ...]:
        return tuple(rule for rule in self.rules.values() if rule.is_active and rule.threshold_minutes is not None)

    def get_single_active_inactivity_rule(self, uow) -> PenaltyRuleSnapshot:
        rules = self.list_active_inactivity_rules(uow)
        if len(rules) != 1:
            raise ValidationError("Expected exactly one active inactivity rule.")
        return rules[0]


class FakePenaltyEventStore:
    def __init__(self, events: tuple[PenaltyEventSnapshot, ...] = ()) -> None:
        self.events = {event.id: event for event in events}

    def add(self, uow, event: PenaltyEventSnapshot) -> None:
        self.events[event.id] = event

    def get(self, uow, penalty_event_id: UUID, *, for_update: bool = False) -> PenaltyEventSnapshot | None:
        return self.events.get(penalty_event_id)

    def find_existing(self, uow, *, rule_code: str, order_id: UUID, order_assignment_id: UUID | None) -> PenaltyEventSnapshot | None:
        for event in self.events.values():
            if event.rule_code == rule_code and event.order_id == order_id and event.order_assignment_id == order_assignment_id:
                return event
        return None

    def waive(self, uow, *, penalty_event_id: UUID, waived_at: datetime, waive_reason: str) -> PenaltyEventSnapshot:
        event = self.events[penalty_event_id]
        updated = replace(event, waived_at=waived_at, waive_reason=waive_reason)
        self.events[penalty_event_id] = updated
        return updated


class FakeInactivityTargetReader:
    def __init__(self, targets: tuple[DueInactivityTargetSnapshot, ...] = ()) -> None:
        self.targets = targets

    def list_due_targets(self, uow, *, due_before: datetime, limit: int) -> tuple[DueInactivityTargetSnapshot, ...]:
        return tuple(target for target in self.targets if target.next_master_action_due_at <= due_before)[:limit]


class RecordingReliabilityService:
    def __init__(self) -> None:
        self.commands: list[ApplyReliabilityDeltaCommand] = []

    def apply_delta(self, command: ApplyReliabilityDeltaCommand, *, uow=None):
        self.commands.append(command)
        return None


class FakeReviewStore:
    def __init__(self, reviews: tuple[ReviewSnapshot, ...] = ()) -> None:
        self.reviews = {review.id: review for review in reviews}

    def add(self, uow, review: ReviewSnapshot) -> None:
        self.reviews[review.id] = review

    def get(self, uow, review_id: UUID, *, for_update: bool = False) -> ReviewSnapshot | None:
        return self.reviews.get(review_id)

    def get_by_order(self, uow, order_id: UUID, *, for_update: bool = False) -> ReviewSnapshot | None:
        for review in self.reviews.values():
            if review.order_id == order_id:
                return review
        return None

    def save(self, uow, review: ReviewSnapshot) -> None:
        self.reviews[review.id] = review


class FakeReviewHistoryStore:
    def __init__(self, history: tuple[ReviewHistorySnapshot, ...] = ()) -> None:
        self.history = {item.id: item for item in history}

    def add(self, uow, review_history: ReviewHistorySnapshot) -> None:
        self.history[review_history.id] = review_history

    def get_latest_for_review(self, uow, review_id: UUID, *, for_update: bool = False) -> ReviewHistorySnapshot | None:
        items = [item for item in self.history.values() if item.review_id == review_id]
        if not items:
            return None
        return max(items, key=lambda item: item.version_no)

    def list_for_master(self, uow, master_profile_id: UUID) -> tuple[ReviewHistorySnapshot, ...]:
        return tuple(self.history.values())

    def save(self, uow, review_history: ReviewHistorySnapshot) -> None:
        self.history[review_history.id] = review_history


class FakeRatingProjection:
    def __init__(self) -> None:
        self.updates: list[dict[str, Any]] = []

    def update_public_rating(self, uow, *, master_profile_id: UUID, approved_review_count: int, average_stars: float) -> None:
        self.updates.append(
            {
                "master_profile_id": master_profile_id,
                "approved_review_count": approved_review_count,
                "average_stars": average_stars,
            }
        )


class FakeMasterProfileStore:
    def __init__(self, profiles: tuple[MasterProfileSnapshot, ...] = ()) -> None:
        self.profiles = {profile.id: profile for profile in profiles}

    def get(self, uow, master_profile_id: UUID, *, for_update: bool = False) -> MasterProfileSnapshot | None:
        return self.profiles.get(master_profile_id)

    def save(self, uow, profile: MasterProfileSnapshot) -> None:
        self.profiles[profile.id] = profile


class RecordingMastersPublicService:
    def __init__(self, profile: MasterProfileSnapshot) -> None:
        self.profile = profile
        self.calls: list[Any] = []

    def set_lifecycle_status(self, command, *, uow=None) -> MasterLifecycleMutationResult:
        self.calls.append(command)
        self.profile = replace(self.profile, lifecycle_status=command.target_status)
        return MasterLifecycleMutationResult(profile=self.profile)


class RecordingReviewsPublicService:
    def __init__(self, result: ReviewModerationResult) -> None:
        self.result = result
        self.calls: list[Any] = []

    def moderate_review(self, command, *, uow=None) -> ReviewModerationResult:
        self.calls.append(command)
        return self.result


class RecordingPenaltiesPublicService:
    def __init__(self, *, apply_result=None, waive_result=None) -> None:
        self.apply_result = apply_result
        self.waive_result = waive_result
        self.apply_calls: list[Any] = []
        self.waive_calls: list[Any] = []

    def apply_penalty(self, command, *, uow=None):
        self.apply_calls.append(command)
        return self.apply_result

    def waive_penalty(self, command, *, uow=None):
        self.waive_calls.append(command)
        return self.waive_result


class FakeAdminQuery:
    def __init__(self, *, master_cases=(), review_cases=(), penalty_cases=(), order_cases=()) -> None:
        self.master_cases = tuple(master_cases)
        self.review_cases = tuple(review_cases)
        self.penalty_cases = tuple(penalty_cases)
        self.order_cases = tuple(order_cases)

    def list_master_cases(self, query):
        return self.master_cases

    def list_review_cases(self, query):
        return self.review_cases

    def list_penalty_cases(self, query):
        return self.penalty_cases

    def list_order_cases(self, query):
        return self.order_cases


class FakeAuditTimelineQuery:
    def __init__(self, result) -> None:
        self.result = result
        self.calls: list[Any] = []

    def query_timeline(self, query):
        self.calls.append(query)
        return self.result


class FakeOutboundEventStore:
    def __init__(self, events: tuple[OutboundEventSnapshot, ...] = ()) -> None:
        self.events = {event.id: event for event in events}
        self.claimed_ids: list[UUID] = []
        self.sent_ids: list[UUID] = []
        self.retried_ids: list[UUID] = []
        self.failed_ids: list[UUID] = []

    def claim_due_batch(self, uow, *, available_before: datetime, batch_size: int, lease_seconds: int) -> tuple[OutboundEventSnapshot, ...]:
        claimed: list[OutboundEventSnapshot] = []
        for event in self.events.values():
            if event.status in {OutboundEventStatus.PENDING, OutboundEventStatus.PROCESSING} and event.available_at <= available_before:
                claimed_event = replace(
                    event,
                    status=OutboundEventStatus.PROCESSING,
                    attempt_count=event.attempt_count + 1,
                    available_at=available_before + timedelta(seconds=lease_seconds),
                )
                self.events[event.id] = claimed_event
                self.claimed_ids.append(event.id)
                claimed.append(claimed_event)
                if len(claimed) == batch_size:
                    break
        return tuple(claimed)

    def mark_sent(self, uow, *, event_id: UUID, sent_at: datetime, attempt_count: int) -> bool:
        event = self.events[event_id]
        if event.status in {OutboundEventStatus.SENT, OutboundEventStatus.FAILED}:
            return False
        self.events[event_id] = replace(event, status=OutboundEventStatus.SENT, sent_at=sent_at, attempt_count=attempt_count, last_error=None, available_at=sent_at)
        self.sent_ids.append(event_id)
        return True

    def schedule_retry(self, uow, *, event_id: UUID, available_at: datetime, error_text: str, attempt_count: int) -> bool:
        event = self.events[event_id]
        if event.status in {OutboundEventStatus.SENT, OutboundEventStatus.FAILED}:
            return False
        self.events[event_id] = replace(event, status=OutboundEventStatus.PENDING, available_at=available_at, attempt_count=attempt_count, last_error=error_text)
        self.retried_ids.append(event_id)
        return True

    def mark_failed(self, uow, *, event_id: UUID, error_text: str, attempt_count: int) -> bool:
        event = self.events[event_id]
        if event.status in {OutboundEventStatus.SENT, OutboundEventStatus.FAILED}:
            return False
        self.events[event_id] = replace(event, status=OutboundEventStatus.FAILED, attempt_count=attempt_count, last_error=error_text)
        self.failed_ids.append(event_id)
        return True


class FakeDeliveryQuery:
    def __init__(self, *, instruction: NotificationDeliveryInstruction | None = None, error: Exception | None = None) -> None:
        self.instruction = instruction
        self.error = error
        self.calls: list[OutboundEventSnapshot] = []

    def build_delivery(self, event: OutboundEventSnapshot, *, uow=None) -> NotificationDeliveryInstruction:
        self.calls.append(event)
        if self.error is not None:
            raise self.error
        if self.instruction is not None:
            return replace(self.instruction, outbound_event_id=event.id)
        return NotificationDeliveryInstruction(outbound_event_id=event.id, channel="telegram", chat_id=1, text="ok")


class FakeTelegramSender:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.sent: list[NotificationDeliveryInstruction] = []

    def send(self, instruction: NotificationDeliveryInstruction) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append(instruction)
