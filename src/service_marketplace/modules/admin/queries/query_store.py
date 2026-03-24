"""Read-only admin operational query adapter."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.modules.admin.queries.dto import (
    ListMasterCasesQuery,
    ListOrderCasesQuery,
    ListPenaltyCasesQuery,
    ListReviewCasesQuery,
    MasterAdminCase,
    OrderOperationalCase,
    PenaltyAdminCase,
    ReviewModerationCase,
)


class SqlAlchemyAdminQueryStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._master_profiles = Base.metadata.tables["master_profiles"]
        self._reviews = Base.metadata.tables["reviews"]
        self._review_history = Base.metadata.tables["review_history"]
        self._penalty_events = Base.metadata.tables["penalty_events"]
        self._orders = Base.metadata.tables["orders"]

    def list_master_cases(self, query: ListMasterCasesQuery) -> tuple[MasterAdminCase, ...]:
        stmt = (
            sa.select(
                self._master_profiles.c.id,
                self._master_profiles.c.public_display_name,
                self._master_profiles.c.lifecycle_status,
                self._master_profiles.c.availability_status,
                self._master_profiles.c.reliability_score_current,
                self._master_profiles.c.updated_at,
            )
            .where(self._master_profiles.c.lifecycle_status != "active")
            .order_by(self._master_profiles.c.updated_at.desc())
            .limit(query.limit)
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            MasterAdminCase(
                master_profile_id=row["id"],
                public_display_name=row["public_display_name"],
                lifecycle_status=row["lifecycle_status"],
                availability_status=row["availability_status"],
                reliability_score_current=row["reliability_score_current"],
                updated_at=row["updated_at"],
            )
            for row in rows
        )

    def list_review_cases(self, query: ListReviewCasesQuery) -> tuple[ReviewModerationCase, ...]:
        stmt = (
            sa.select(
                self._reviews.c.id.label("review_id"),
                self._reviews.c.order_id,
                self._reviews.c.master_profile_id,
                self._reviews.c.latest_version_no,
                self._review_history.c.moderation_status,
                self._review_history.c.stars,
                self._review_history.c.comment_text,
                self._review_history.c.created_at,
            )
            .select_from(
                self._reviews.join(
                    self._review_history,
                    sa.and_(
                        self._review_history.c.review_id == self._reviews.c.id,
                        self._review_history.c.version_no == self._reviews.c.latest_version_no,
                    ),
                )
            )
            .order_by(self._review_history.c.created_at.desc())
            .limit(query.limit)
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            ReviewModerationCase(
                review_id=row["review_id"],
                order_id=row["order_id"],
                master_profile_id=row["master_profile_id"],
                latest_version_no=row["latest_version_no"],
                moderation_status=row["moderation_status"],
                stars=row["stars"],
                comment_text=row["comment_text"],
                created_at=row["created_at"],
            )
            for row in rows
        )

    def list_penalty_cases(self, query: ListPenaltyCasesQuery) -> tuple[PenaltyAdminCase, ...]:
        stmt = (
            sa.select(
                self._penalty_events.c.id,
                self._penalty_events.c.order_id,
                self._penalty_events.c.master_profile_id,
                self._penalty_events.c.rule_code,
                self._penalty_events.c.created_at,
                self._penalty_events.c.waived_at,
                self._penalty_events.c.waive_reason,
            )
            .order_by(self._penalty_events.c.created_at.desc())
            .limit(query.limit)
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            PenaltyAdminCase(
                penalty_event_id=row["id"],
                order_id=row["order_id"],
                master_profile_id=row["master_profile_id"],
                rule_code=row["rule_code"],
                created_at=row["created_at"],
                waived_at=row["waived_at"],
                waive_reason=row["waive_reason"],
            )
            for row in rows
        )

    def list_order_cases(self, query: ListOrderCasesQuery) -> tuple[OrderOperationalCase, ...]:
        stmt = (
            sa.select(
                self._orders.c.id,
                self._orders.c.client_profile_id,
                self._orders.c.assigned_master_profile_id,
                self._orders.c.status,
                self._orders.c.next_master_action_due_at,
                self._orders.c.updated_at,
            )
            .where(
                self._orders.c.status.in_(
                    ("open_for_offers", "assigned", "in_progress", "waiting_client_confirmation", "canceled", "expired")
                )
            )
            .order_by(
                self._orders.c.next_master_action_due_at.asc().nulls_last(),
                self._orders.c.updated_at.desc(),
            )
            .limit(query.limit)
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            OrderOperationalCase(
                order_id=row["id"],
                client_profile_id=row["client_profile_id"],
                assigned_master_profile_id=row["assigned_master_profile_id"],
                status=row["status"],
                next_master_action_due_at=row["next_master_action_due_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        )
