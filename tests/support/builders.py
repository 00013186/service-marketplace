from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from service_marketplace.modules.dispatch.application.dto import OrderAssignmentSnapshot, OrderOfferSnapshot
from service_marketplace.modules.dispatch.domain.eligibility import DispatchCandidate
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus
from service_marketplace.modules.masters.application.dto import MasterProfileSnapshot
from service_marketplace.modules.masters.domain.enums import MasterAvailabilityStatus, MasterLifecycleStatus
from service_marketplace.modules.notifications.application.dto import OutboundEventSnapshot
from service_marketplace.modules.notifications.domain.enums import OutboundEventStatus
from service_marketplace.modules.orders.application.dto import OrderSnapshot
from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.penalties.application.dto import DueInactivityTargetSnapshot, PenaltyEventSnapshot, PenaltyRuleSnapshot
from service_marketplace.modules.reviews.application.dto import ReviewHistorySnapshot, ReviewSnapshot
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus
from service_marketplace.modules.telegram_gateway.application.dto import NormalizedTelegramUpdate


def _dt() -> datetime:
    return datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def build_order_snapshot(**overrides) -> OrderSnapshot:
    return OrderSnapshot(
        id=overrides.pop("id", uuid4()),
        client_profile_id=overrides.pop("client_profile_id", uuid4()),
        service_category_id=overrides.pop("service_category_id", uuid4()),
        service_area_id=overrides.pop("service_area_id", uuid4()),
        status=overrides.pop("status", OrderStatus.SUBMITTED),
        description=overrides.pop("description", "Fix sink"),
        assigned_master_profile_id=overrides.pop("assigned_master_profile_id", None),
        budget_note=overrides.pop("budget_note", None),
        address_text=overrides.pop("address_text", None),
        last_meaningful_master_action_at=overrides.pop("last_meaningful_master_action_at", None),
        next_master_action_due_at=overrides.pop("next_master_action_due_at", None),
        completed_at=overrides.pop("completed_at", None),
        canceled_at=overrides.pop("canceled_at", None),
        created_at=overrides.pop("created_at", _dt()),
        updated_at=overrides.pop("updated_at", _dt()),
        **overrides,
    )


def build_dispatch_candidate(**overrides) -> DispatchCandidate:
    return DispatchCandidate(
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        service_category_id=overrides.pop("service_category_id", uuid4()),
        service_area_id=overrides.pop("service_area_id", uuid4()),
        lifecycle_status=overrides.pop("lifecycle_status", "active"),
        availability_status=overrides.pop("availability_status", "available"),
        reliability_score=overrides.pop("reliability_score", 50),
        has_active_order=overrides.pop("has_active_order", False),
        fairness_cursor=overrides.pop("fairness_cursor", _dt()),
        previously_offered=overrides.pop("previously_offered", False),
        **overrides,
    )


def build_offer_snapshot(**overrides) -> OrderOfferSnapshot:
    return OrderOfferSnapshot(
        id=overrides.pop("id", uuid4()),
        order_id=overrides.pop("order_id", uuid4()),
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        dispatch_batch_no=overrides.pop("dispatch_batch_no", 1),
        status=overrides.pop("status", OrderOfferStatus.PENDING),
        offered_at=overrides.pop("offered_at", _dt()),
        expires_at=overrides.pop("expires_at", _dt()),
        responded_at=overrides.pop("responded_at", None),
        **overrides,
    )


def build_assignment_snapshot(**overrides) -> OrderAssignmentSnapshot:
    return OrderAssignmentSnapshot(
        id=overrides.pop("id", uuid4()),
        order_id=overrides.pop("order_id", uuid4()),
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        status=overrides.pop("status", OrderAssignmentStatus.ACTIVE),
        assigned_at=overrides.pop("assigned_at", _dt()),
        closed_at=overrides.pop("closed_at", None),
        revoked_reason=overrides.pop("revoked_reason", None),
        **overrides,
    )


def build_penalty_rule_snapshot(**overrides) -> PenaltyRuleSnapshot:
    return PenaltyRuleSnapshot(
        id=overrides.pop("id", uuid4()),
        rule_code=overrides.pop("rule_code", "inactivity_1h"),
        is_active=overrides.pop("is_active", True),
        description=overrides.pop("description", "Inactivity rule"),
        threshold_minutes=overrides.pop("threshold_minutes", 60),
        reliability_delta=overrides.pop("reliability_delta", -10),
        config_json=overrides.pop("config_json", {"revokes_assignment": True, "reopens_order": True, "flags_admin_visibility": True}),
        created_at=overrides.pop("created_at", _dt()),
        updated_at=overrides.pop("updated_at", _dt()),
        **overrides,
    )


def build_penalty_event_snapshot(**overrides) -> PenaltyEventSnapshot:
    return PenaltyEventSnapshot(
        id=overrides.pop("id", uuid4()),
        penalty_rule_id=overrides.pop("penalty_rule_id", uuid4()),
        order_id=overrides.pop("order_id", uuid4()),
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        order_assignment_id=overrides.pop("order_assignment_id", uuid4()),
        rule_code=overrides.pop("rule_code", "inactivity_1h"),
        rule_snapshot_json=overrides.pop("rule_snapshot_json", {"reliability_delta": -10}),
        created_at=overrides.pop("created_at", _dt()),
        waived_at=overrides.pop("waived_at", None),
        waive_reason=overrides.pop("waive_reason", None),
        **overrides,
    )


def build_due_inactivity_target(**overrides) -> DueInactivityTargetSnapshot:
    return DueInactivityTargetSnapshot(
        order_id=overrides.pop("order_id", uuid4()),
        assignment_id=overrides.pop("assignment_id", uuid4()),
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        next_master_action_due_at=overrides.pop("next_master_action_due_at", _dt()),
        **overrides,
    )


def build_review_snapshot(**overrides) -> ReviewSnapshot:
    return ReviewSnapshot(
        id=overrides.pop("id", uuid4()),
        order_id=overrides.pop("order_id", uuid4()),
        client_profile_id=overrides.pop("client_profile_id", uuid4()),
        master_profile_id=overrides.pop("master_profile_id", uuid4()),
        latest_version_no=overrides.pop("latest_version_no", 1),
        edit_window_ends_at=overrides.pop("edit_window_ends_at", _dt()),
        created_at=overrides.pop("created_at", _dt()),
        updated_at=overrides.pop("updated_at", _dt()),
        **overrides,
    )


def build_review_history_snapshot(**overrides) -> ReviewHistorySnapshot:
    return ReviewHistorySnapshot(
        id=overrides.pop("id", uuid4()),
        review_id=overrides.pop("review_id", uuid4()),
        version_no=overrides.pop("version_no", 1),
        stars=overrides.pop("stars", 5),
        comment_text=overrides.pop("comment_text", "Great job"),
        moderation_status=overrides.pop("moderation_status", ReviewModerationStatus.APPROVED),
        created_at=overrides.pop("created_at", _dt()),
        **overrides,
    )


def build_master_profile_snapshot(**overrides) -> MasterProfileSnapshot:
    return MasterProfileSnapshot(
        id=overrides.pop("id", uuid4()),
        user_id=overrides.pop("user_id", uuid4()),
        lifecycle_status=overrides.pop("lifecycle_status", MasterLifecycleStatus.PENDING_VERIFICATION),
        availability_status=overrides.pop("availability_status", MasterAvailabilityStatus.OFFLINE),
        public_display_name=overrides.pop("public_display_name", "Master"),
        reliability_score_current=overrides.pop("reliability_score_current", 50),
        public_rating_avg=overrides.pop("public_rating_avg", 0.0),
        public_rating_count=overrides.pop("public_rating_count", 0),
        created_at=overrides.pop("created_at", _dt()),
        updated_at=overrides.pop("updated_at", _dt()),
        **overrides,
    )


def build_outbound_event_snapshot(**overrides) -> OutboundEventSnapshot:
    return OutboundEventSnapshot(
        id=overrides.pop("id", uuid4()),
        aggregate_type=overrides.pop("aggregate_type", "dispatch_offer"),
        aggregate_id=overrides.pop("aggregate_id", str(uuid4())),
        event_type=overrides.pop("event_type", "dispatch.offer_created"),
        channel=overrides.pop("channel", "telegram"),
        recipient_ref=overrides.pop("recipient_ref", f"master_profile:{uuid4()}"),
        payload=overrides.pop("payload", {}),
        status=overrides.pop("status", OutboundEventStatus.PENDING),
        attempt_count=overrides.pop("attempt_count", 0),
        available_at=overrides.pop("available_at", _dt()),
        sent_at=overrides.pop("sent_at", None),
        last_error=overrides.pop("last_error", None),
        **overrides,
    )


def build_normalized_update(**overrides) -> NormalizedTelegramUpdate:
    return NormalizedTelegramUpdate(
        update_id=overrides.pop("update_id", 1),
        update_type=overrides.pop("update_type", "message"),
        telegram_user_id=overrides.pop("telegram_user_id", 1001),
        chat_id=overrides.pop("chat_id", 2002),
        message_id=overrides.pop("message_id", 10),
        text=overrides.pop("text", "/start"),
        callback_query_id=overrides.pop("callback_query_id", None),
        callback_data=overrides.pop("callback_data", None),
        **overrides,
    )


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]
