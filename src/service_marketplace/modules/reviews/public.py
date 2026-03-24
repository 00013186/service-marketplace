"""Public reviews service contracts for cross-module use."""

from __future__ import annotations

from typing import Protocol

from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.reviews.application.dto import (
    EditReviewCommand,
    ModerateReviewCommand,
    RebuildPublicRatingCommand,
    RebuildPublicRatingResult,
    ReviewModerationResult,
    ReviewMutationResult,
    SubmitReviewCommand,
)


class ReviewsPublicService(Protocol):
    def submit_review(
        self,
        command: SubmitReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewMutationResult:
        ...

    def edit_review(
        self,
        command: EditReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewMutationResult:
        ...

    def moderate_review(
        self,
        command: ModerateReviewCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> ReviewModerationResult:
        ...

    def rebuild_public_rating(
        self,
        command: RebuildPublicRatingCommand,
        *,
        uow: UnitOfWork | None = None,
    ) -> RebuildPublicRatingResult:
        ...
