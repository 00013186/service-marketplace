"""Reviews application services."""

from __future__ import annotations

from dataclasses import replace
from typing import Callable, TypeVar
from uuid import uuid4

from service_marketplace.common.clock import Clock, SystemClock
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reviews.application.dto import (
    EditReviewCommand,
    ModerateReviewCommand,
    OutboundReviewEvent,
    PublicRatingAggregateResult,
    RebuildPublicRatingCommand,
    RebuildPublicRatingResult,
    ReviewHistorySnapshot,
    ReviewModerationResult,
    ReviewMutationResult,
    ReviewSnapshot,
    SubmitReviewCommand,
)
from service_marketplace.modules.reviews.application.ports import (
    AuditPort,
    OrdersServicePort,
    OutboundEventPort,
    RatingProjectionPort,
    ReviewHistoryStorePort,
    ReviewStorePort,
    ReviewsUnitOfWorkFactory,
)
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus
from service_marketplace.modules.reviews.domain.errors import ReviewLatestVersionMismatchError, ReviewNotFoundError
from service_marketplace.modules.reviews.domain.moderation_policy import assert_moderation_transition_allowed
from service_marketplace.modules.reviews.domain.rating_aggregation import (
    RatingInputVersion,
    build_public_rating_aggregate,
    latest_approved_versions,
)
from service_marketplace.modules.reviews.domain.review_policy import (
    assert_edit_allowed,
    assert_no_existing_review,
    build_review_creation_decision,
    next_version_no,
)


T = TypeVar("T")


class ReviewsService:
    def __init__(
        self,
        *,
        review_store: ReviewStorePort,
        review_history_store: ReviewHistoryStorePort,
        orders_service: OrdersServicePort,
        rating_projection: RatingProjectionPort,
        audit: AuditPort,
        outbound_events: OutboundEventPort,
        uow_factory: ReviewsUnitOfWorkFactory,
        clock: Clock | None = None,
    ) -> None:
        self._review_store = review_store
        self._review_history_store = review_history_store
        self._orders_service = orders_service
        self._rating_projection = rating_projection
        self._audit = audit
        self._outbound_events = outbound_events
        self._uow_factory = uow_factory
        self._clock = clock or SystemClock()

    def submit_review(
        self,
        command: SubmitReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewMutationResult:
        def operation(active_uow: UnitOfWork) -> ReviewMutationResult:
            order = self._orders_service.get_order(command.order_id, uow=active_uow)
            existing_review = self._review_store.get_by_order(active_uow, command.order_id, for_update=True)
            assert_no_existing_review(existing_review.id if existing_review is not None else None)
            decision = build_review_creation_decision(
                order_id=order.id,
                order_status=order.status,
                order_client_profile_id=order.client_profile_id,
                acting_client_profile_id=command.client_profile_id,
                assigned_master_profile_id=order.assigned_master_profile_id,
                submitted_at=command.submitted_at,
            )
            review = ReviewSnapshot(
                id=uuid4(),
                order_id=decision.order_id,
                client_profile_id=decision.client_profile_id,
                master_profile_id=decision.master_profile_id,
                latest_version_no=decision.first_version_no,
                edit_window_ends_at=decision.edit_window_ends_at,
                created_at=command.submitted_at,
                updated_at=command.submitted_at,
            )
            review_version = ReviewHistorySnapshot(
                id=uuid4(),
                review_id=review.id,
                version_no=decision.first_version_no,
                stars=command.stars,
                comment_text=command.comment_text,
                moderation_status=ReviewModerationStatus.APPROVED,
                created_at=command.submitted_at,
            )
            self._review_store.add(active_uow, review)
            self._review_history_store.add(active_uow, review_version)
            public_rating = self._rebuild_public_rating(active_uow, review.master_profile_id)
            self._write_audit(
                active_uow,
                event_name="review.submitted",
                aggregate_id=review.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            self._outbound_events.enqueue(
                active_uow,
                OutboundReviewEvent(
                    event_type="review.submitted",
                    aggregate_type="review",
                    channel="telegram",
                    recipient_ref=f"master_profile:{review.master_profile_id}",
                    aggregate_id=review.id,
                    payload={"order_id": str(review.order_id), "master_profile_id": str(review.master_profile_id)},
                ),
            )
            return ReviewMutationResult(review=review, version=review_version, public_rating=public_rating)

        return self._run_in_uow(uow, operation)

    def edit_review(
        self,
        command: EditReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewMutationResult:
        def operation(active_uow: UnitOfWork) -> ReviewMutationResult:
            review = self._review_store.get(active_uow, command.review_id, for_update=True)
            if review is None:
                raise ReviewNotFoundError(f"Review {command.review_id} was not found.")
            assert_edit_allowed(
                review_client_profile_id=review.client_profile_id,
                acting_client_profile_id=command.client_profile_id,
                edit_window_ends_at=review.edit_window_ends_at,
                edited_at=command.edited_at,
            )
            version_no = next_version_no(review.latest_version_no)
            updated_review = replace(review, latest_version_no=version_no, updated_at=command.edited_at)
            review_version = ReviewHistorySnapshot(
                id=uuid4(),
                review_id=review.id,
                version_no=version_no,
                stars=command.stars,
                comment_text=command.comment_text,
                moderation_status=ReviewModerationStatus.APPROVED,
                created_at=command.edited_at,
            )
            self._review_store.save(active_uow, updated_review)
            self._review_history_store.add(active_uow, review_version)
            public_rating = self._rebuild_public_rating(active_uow, updated_review.master_profile_id)
            self._write_audit(
                active_uow,
                event_name="review.edited",
                aggregate_id=updated_review.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            self._outbound_events.enqueue(
                active_uow,
                OutboundReviewEvent(
                    event_type="review.edited",
                    aggregate_type="review",
                    channel="telegram",
                    recipient_ref=f"master_profile:{updated_review.master_profile_id}",
                    aggregate_id=updated_review.id,
                    payload={"review_id": str(updated_review.id), "master_profile_id": str(updated_review.master_profile_id)},
                ),
            )
            return ReviewMutationResult(review=updated_review, version=review_version, public_rating=public_rating)

        return self._run_in_uow(uow, operation)

    def moderate_review(
        self,
        command: ModerateReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewModerationResult:
        def operation(active_uow: UnitOfWork) -> ReviewModerationResult:
            review = self._review_store.get(active_uow, command.review_id, for_update=True)
            if review is None:
                raise ReviewNotFoundError(f"Review {command.review_id} was not found.")
            latest_version = self._review_history_store.get_latest_for_review(
                active_uow,
                command.review_id,
                for_update=True,
            )
            if latest_version is None or latest_version.version_no != review.latest_version_no:
                raise ReviewLatestVersionMismatchError(
                    f"Review {command.review_id} latest version could not be resolved for moderation."
                )
            assert_moderation_transition_allowed(latest_version.moderation_status, command.target_status)
            updated_version = replace(latest_version, moderation_status=command.target_status)
            self._review_history_store.save(active_uow, updated_version)
            public_rating = self._rebuild_public_rating(active_uow, review.master_profile_id)
            payload = {"target_status": command.target_status.value}
            if command.event_payload:
                payload.update(dict(command.event_payload))
            self._write_audit(
                active_uow,
                event_name="review.moderated",
                aggregate_id=review.id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=payload,
            )
            return ReviewModerationResult(
                review=review,
                version=updated_version,
                public_rating=public_rating,
            )

        return self._run_in_uow(uow, operation)

    def rebuild_public_rating(
        self,
        command: RebuildPublicRatingCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RebuildPublicRatingResult:
        def operation(active_uow: UnitOfWork) -> RebuildPublicRatingResult:
            recalculated_at = command.occurred_at or self._clock.now()
            public_rating = self._rebuild_public_rating(active_uow, command.master_profile_id)
            self._write_audit(
                active_uow,
                event_name="review.public_rating_rebuilt",
                aggregate_id=command.master_profile_id,
                actor_type=command.actor_type,
                actor_ref=command.actor_ref,
                payload=command.event_payload,
            )
            return RebuildPublicRatingResult(public_rating=public_rating, recalculated_at=recalculated_at)

        return self._run_in_uow(uow, operation)

    def _rebuild_public_rating(self, active_uow: UnitOfWork, master_profile_id) -> PublicRatingAggregateResult:
        history_rows = self._review_history_store.list_for_master(active_uow, master_profile_id)
        aggregate = build_public_rating_aggregate(
            latest_approved_versions(
                RatingInputVersion(
                    review_id=row.review_id,
                    version_no=row.version_no,
                    stars=row.stars,
                    moderation_status=row.moderation_status,
                )
                for row in history_rows
            )
        )
        self._rating_projection.update_public_rating(
            active_uow,
            master_profile_id=master_profile_id,
            approved_review_count=aggregate.approved_review_count,
            average_stars=aggregate.average_stars,
        )
        return PublicRatingAggregateResult(
            master_profile_id=master_profile_id,
            approved_review_count=aggregate.approved_review_count,
            average_stars=aggregate.average_stars,
        )

    def _write_audit(
        self,
        active_uow: UnitOfWork,
        *,
        event_name: str,
        aggregate_id,
        actor_type: str | None,
        actor_ref: str | None,
        payload,
    ) -> None:
        self._audit.write(
            active_uow,
            event_name=event_name,
            aggregate_type="review",
            aggregate_id=aggregate_id,
            actor_type=actor_type,
            actor_ref=actor_ref,
            payload=payload,
        )

    def _run_in_uow(self, uow: UnitOfWork | None, operation: Callable[[UnitOfWork], T]) -> T:
        if uow is not None:
            return operation(uow)
        with self._uow_factory() as managed_uow:
            try:
                result = operation(managed_uow)
            except Exception:
                managed_uow.rollback()
                raise
            managed_uow.commit()
            return result
