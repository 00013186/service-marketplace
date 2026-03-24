from __future__ import annotations

from service_marketplace.modules.orders.domain.enums import OrderStatus
from service_marketplace.modules.reviews.application.dto import ModerateReviewCommand, SubmitReviewCommand
from service_marketplace.modules.reviews.application.service import ReviewsService
from service_marketplace.modules.reviews.domain.enums import ReviewModerationStatus
from tests.support.assertions import assert_outbound_enqueued_once, assert_single_audit_event
from tests.support.builders import build_order_snapshot, build_review_history_snapshot, build_review_snapshot
from tests.support.fakes import FakeRatingProjection, FakeReviewHistoryStore, FakeReviewStore, FakeUnitOfWorkFactory, RecordingAuditPort, RecordingOrdersPublicService, RecordingOutboundPort


def build_service(fake_clock, *, order, reviews=(), history=()):
    audit = RecordingAuditPort()
    outbound = RecordingOutboundPort()
    projection = FakeRatingProjection()
    service = ReviewsService(
        review_store=FakeReviewStore(tuple(reviews)),
        review_history_store=FakeReviewHistoryStore(tuple(history)),
        orders_service=RecordingOrdersPublicService((order,)),
        rating_projection=projection,
        audit=audit,
        outbound_events=outbound,
        uow_factory=FakeUnitOfWorkFactory(),
        clock=fake_clock,
    )
    return service, projection, audit, outbound


def test_submit_review_creates_first_version_and_updates_projection(fake_clock):
    client_id = __import__("uuid").uuid4()
    master_id = __import__("uuid").uuid4()
    order = build_order_snapshot(
        status=OrderStatus.COMPLETED,
        client_profile_id=client_id,
        assigned_master_profile_id=master_id,
    )
    service, projection, audit, outbound = build_service(fake_clock, order=order)

    result = service.submit_review(
        SubmitReviewCommand(
            order_id=order.id,
            client_profile_id=client_id,
            stars=5,
            comment_text="Great job",
            submitted_at=fake_clock.now(),
            actor_ref="client-1",
        )
    )

    assert result.review.latest_version_no == 1
    assert result.version.moderation_status is ReviewModerationStatus.APPROVED
    assert projection.updates[-1]["approved_review_count"] == 1
    assert projection.updates[-1]["average_stars"] == 5.0
    assert_single_audit_event(audit, event_name="review.submitted")
    assert_outbound_enqueued_once(outbound, event_type="review.submitted")


def test_moderate_review_updates_latest_version_and_rebuilds_rating(fake_clock):
    review = build_review_snapshot(latest_version_no=2)
    previous_version = build_review_history_snapshot(review_id=review.id, version_no=1, stars=4)
    latest_version = build_review_history_snapshot(review_id=review.id, version_no=2, stars=5)
    order = build_order_snapshot(status=OrderStatus.COMPLETED, assigned_master_profile_id=review.master_profile_id)
    service, projection, audit, outbound = build_service(
        fake_clock,
        order=order,
        reviews=(review,),
        history=(previous_version, latest_version),
    )

    result = service.moderate_review(
        ModerateReviewCommand(
            review_id=review.id,
            target_status=ReviewModerationStatus.HIDDEN,
            actor_ref="admin-1",
        )
    )

    assert result.version.moderation_status is ReviewModerationStatus.HIDDEN
    assert projection.updates[-1]["approved_review_count"] == 1
    assert projection.updates[-1]["average_stars"] == 4.0
    event = assert_single_audit_event(audit, event_name="review.moderated")
    assert event["payload"]["target_status"] == ReviewModerationStatus.HIDDEN.value
    assert outbound.events == []
