"""Centralized review submission and edit rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from service_marketplace.modules.orders.public import OrderStatus

from service_marketplace.modules.reviews.domain.errors import (
    DuplicateReviewError,
    OrderNotCompletedForReviewError,
    ReviewClientMismatchError,
    ReviewEditWindowExpiredError,
)


REVIEW_EDIT_WINDOW = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class ReviewCreationDecision:
    order_id: UUID
    client_profile_id: UUID
    master_profile_id: UUID
    first_version_no: int
    edit_window_ends_at: datetime


def assert_order_completed(order_status: OrderStatus) -> None:
    if order_status is not OrderStatus.COMPLETED:
        raise OrderNotCompletedForReviewError("Reviews can be submitted only for completed orders.")


def assert_client_matches(order_client_profile_id: UUID, acting_client_profile_id: UUID) -> None:
    if order_client_profile_id != acting_client_profile_id:
        raise ReviewClientMismatchError("Only the client who owns the order may submit or edit the review.")


def assert_no_existing_review(existing_review_id: UUID | None) -> None:
    if existing_review_id is not None:
        raise DuplicateReviewError("Exactly one review is allowed per completed order.")


def build_review_creation_decision(
    *,
    order_id: UUID,
    order_status: OrderStatus,
    order_client_profile_id: UUID,
    acting_client_profile_id: UUID,
    assigned_master_profile_id: UUID | None,
    submitted_at: datetime,
) -> ReviewCreationDecision:
    assert_order_completed(order_status)
    assert_client_matches(order_client_profile_id, acting_client_profile_id)
    if assigned_master_profile_id is None:
        raise OrderNotCompletedForReviewError("Completed orders must have an assigned master to be reviewed.")
    return ReviewCreationDecision(
        order_id=order_id,
        client_profile_id=acting_client_profile_id,
        master_profile_id=assigned_master_profile_id,
        first_version_no=1,
        edit_window_ends_at=submitted_at + REVIEW_EDIT_WINDOW,
    )


def assert_edit_allowed(
    *,
    review_client_profile_id: UUID,
    acting_client_profile_id: UUID,
    edit_window_ends_at: datetime | None,
    edited_at: datetime,
) -> None:
    assert_client_matches(review_client_profile_id, acting_client_profile_id)
    if edit_window_ends_at is None or edited_at > edit_window_ends_at:
        raise ReviewEditWindowExpiredError("Review edits are allowed only within 24 hours after submission.")


def next_version_no(current_latest_version_no: int) -> int:
    return current_latest_version_no + 1