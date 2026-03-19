"""Phase 2 MVP persistence foundation.

Revision ID: 0001_phase2_mvp_foundation
Revises:
Create Date: 2026-03-18 00:00:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_phase2_mvp_foundation"
down_revision = None
branch_labels = None
depends_on = None


master_lifecycle_status = sa.Enum(
    "pending_application",
    "pending_verification",
    "active",
    "paused_by_master",
    "temporarily_blocked",
    "suspended",
    "deactivated",
    name="master_lifecycle_status",
)
master_availability_status = sa.Enum(
    "available",
    "busy",
    "offline",
    name="master_availability_status",
)
order_status = sa.Enum(
    "draft",
    "submitted",
    "open_for_offers",
    "assigned",
    "in_progress",
    "waiting_client_confirmation",
    "completed",
    "canceled",
    "expired",
    name="order_status",
)
order_offer_status = sa.Enum(
    "pending",
    "accepted",
    "declined",
    "expired",
    "closed",
    name="order_offer_status",
)
order_assignment_status = sa.Enum(
    "active",
    "completed",
    "revoked",
    "canceled",
    name="order_assignment_status",
)
review_moderation_status = sa.Enum(
    "approved",
    "hidden",
    name="review_moderation_status",
)
outbound_event_status = sa.Enum(
    "pending",
    "processing",
    "sent",
    "failed",
    name="outbound_event_status",
)


def _id_column() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False)


def _created_at_column() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"))


def _updated_at_column() -> sa.Column:
    return sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"))


def upgrade() -> None:
    bind = op.get_bind()
    for enum_type in (
        master_lifecycle_status,
        master_availability_status,
        order_status,
        order_offer_status,
        order_assignment_status,
        review_moderation_status,
        outbound_event_status,
    ):
        enum_type.create(bind, checkfirst=True)

    op.create_table(
        "users",
        _id_column(),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "service_categories",
        _id_column(),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_categories.id"), nullable=True),
        sa.Column("slug", sa.String(length=120), nullable=False, unique=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "service_areas",
        _id_column(),
        sa.Column("slug", sa.String(length=120), nullable=False, unique=True),
        sa.Column("city_name", sa.String(length=255), nullable=False),
        sa.Column("district_name", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "telegram_accounts",
        _id_column(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("first_name", sa.String(length=255), nullable=True),
        sa.Column("last_name", sa.String(length=255), nullable=True),
        sa.Column("language_code", sa.String(length=32), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "client_profiles",
        _id_column(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, unique=True),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "master_profiles",
        _id_column(),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, unique=True),
        sa.Column("public_display_name", sa.String(length=255), nullable=True),
        sa.Column(
            "lifecycle_status",
            master_lifecycle_status,
            nullable=False,
            server_default=sa.text("'pending_application'::master_lifecycle_status"),
        ),
        sa.Column(
            "availability_status",
            master_availability_status,
            nullable=False,
            server_default=sa.text("'offline'::master_availability_status"),
        ),
        sa.Column("reliability_score_current", sa.Integer(), nullable=False, server_default=sa.text("50")),
        sa.Column("public_rating_avg", sa.Numeric(4, 2), nullable=False, server_default=sa.text("0")),
        sa.Column("public_rating_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "master_categories",
        _id_column(),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("service_category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_categories.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        _created_at_column(),
        _updated_at_column(),
        sa.UniqueConstraint("master_profile_id", "service_category_id"),
    )

    op.create_table(
        "master_service_areas",
        _id_column(),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("service_area_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_areas.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        _created_at_column(),
        _updated_at_column(),
        sa.UniqueConstraint("master_profile_id", "service_area_id"),
    )

    op.create_table(
        "orders",
        _id_column(),
        sa.Column("client_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("client_profiles.id"), nullable=False),
        sa.Column("service_category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_categories.id"), nullable=False),
        sa.Column("service_area_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("service_areas.id"), nullable=False),
        sa.Column("assigned_master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=True),
        sa.Column("status", order_status, nullable=False, server_default=sa.text("'draft'::order_status")),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("budget_note", sa.Text(), nullable=True),
        sa.Column("address_text", sa.Text(), nullable=True),
        sa.Column("last_meaningful_master_action_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_master_action_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("canceled_at", sa.DateTime(timezone=True), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )
    op.create_index("ix_orders_status", "orders", ["status"], unique=False)
    op.create_index("ix_orders_next_master_action_due_at", "orders", ["next_master_action_due_at"], unique=False)

    op.create_table(
        "order_offers",
        _id_column(),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("dispatch_batch_no", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", order_offer_status, nullable=False, server_default=sa.text("'pending'::order_offer_status")),
        sa.Column("offered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        _created_at_column(),
        _updated_at_column(),
        sa.UniqueConstraint("order_id", "master_profile_id"),
    )
    op.create_index("ix_order_offers_status_expires_at", "order_offers", ["status", "expires_at"], unique=False)

    op.create_table(
        "order_assignments",
        _id_column(),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column(
            "status",
            order_assignment_status,
            nullable=False,
            server_default=sa.text("'active'::order_assignment_status"),
        ),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=255), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )
    op.create_index(
        "uq_order_assignments_active_order",
        "order_assignments",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'::order_assignment_status"),
    )
    op.create_index(
        "uq_order_assignments_active_master",
        "order_assignments",
        ["master_profile_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'::order_assignment_status"),
    )

    op.create_table(
        "order_events",
        _id_column(),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("event_type", sa.String(length=120), nullable=False),
        sa.Column("actor_type", sa.String(length=64), nullable=True),
        sa.Column("actor_ref", sa.String(length=255), nullable=True),
        sa.Column("payload_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        _created_at_column(),
    )
    op.create_index("ix_order_events_order_id_created_at", "order_events", ["order_id", "created_at"], unique=False)

    op.create_table(
        "reviews",
        _id_column(),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), nullable=False, unique=True),
        sa.Column("client_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("client_profiles.id"), nullable=False),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("latest_version_no", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("edit_window_ends_at", sa.DateTime(timezone=True), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "review_history",
        _id_column(),
        sa.Column("review_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("reviews.id"), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("comment_text", sa.Text(), nullable=True),
        sa.Column(
            "moderation_status",
            review_moderation_status,
            nullable=False,
            server_default=sa.text("'approved'::review_moderation_status"),
        ),
        _created_at_column(),
        sa.UniqueConstraint("review_id", "version_no"),
        sa.CheckConstraint("stars >= 1 AND stars <= 5", name="stars_between_1_and_5"),
    )
    op.create_index("ix_review_history_review_id_created_at", "review_history", ["review_id", "created_at"], unique=False)

    op.create_table(
        "penalty_rules",
        _id_column(),
        sa.Column("rule_code", sa.String(length=120), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("threshold_minutes", sa.Integer(), nullable=True),
        sa.Column("reliability_delta", sa.Integer(), nullable=True),
        sa.Column("config_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )

    op.create_table(
        "penalty_events",
        _id_column(),
        sa.Column("penalty_rule_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("penalty_rules.id"), nullable=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("order_assignment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("order_assignments.id"), nullable=True),
        sa.Column("rule_code", sa.String(length=120), nullable=False),
        sa.Column("rule_snapshot_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("waived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("waive_reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_penalty_events_master_profile_id_created_at", "penalty_events", ["master_profile_id", "created_at"], unique=False)

    op.create_table(
        "reliability_score_ledger",
        _id_column(),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("source_type", sa.String(length=120), nullable=False),
        sa.Column("source_id", sa.String(length=255), nullable=True),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_reliability_score_ledger_master_profile_id_created_at",
        "reliability_score_ledger",
        ["master_profile_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "reliability_snapshots",
        _id_column(),
        sa.Column("master_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("master_profiles.id"), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_reliability_snapshots_master_profile_id_created_at",
        "reliability_snapshots",
        ["master_profile_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "processed_telegram_updates",
        _id_column(),
        sa.Column("telegram_update_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("update_type", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "outbound_events",
        _id_column(),
        sa.Column("aggregate_type", sa.String(length=120), nullable=False),
        sa.Column("aggregate_id", sa.String(length=255), nullable=True),
        sa.Column("event_type", sa.String(length=120), nullable=False),
        sa.Column("channel", sa.String(length=64), nullable=False),
        sa.Column("recipient_ref", sa.String(length=255), nullable=False),
        sa.Column("payload_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status",
            outbound_event_status,
            nullable=False,
            server_default=sa.text("'pending'::outbound_event_status"),
        ),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )
    op.create_index("ix_outbound_events_status_available_at", "outbound_events", ["status", "available_at"], unique=False)

    op.create_table(
        "system_settings",
        _id_column(),
        sa.Column("key", sa.String(length=120), nullable=False, unique=True),
        sa.Column("value_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        _created_at_column(),
        _updated_at_column(),
    )


def downgrade() -> None:
    op.drop_table("system_settings")

    op.drop_index("ix_outbound_events_status_available_at", table_name="outbound_events")
    op.drop_table("outbound_events")

    op.drop_table("processed_telegram_updates")

    op.drop_index("ix_reliability_snapshots_master_profile_id_created_at", table_name="reliability_snapshots")
    op.drop_table("reliability_snapshots")

    op.drop_index("ix_reliability_score_ledger_master_profile_id_created_at", table_name="reliability_score_ledger")
    op.drop_table("reliability_score_ledger")

    op.drop_index("ix_penalty_events_master_profile_id_created_at", table_name="penalty_events")
    op.drop_table("penalty_events")
    op.drop_table("penalty_rules")

    op.drop_index("ix_review_history_review_id_created_at", table_name="review_history")
    op.drop_table("review_history")
    op.drop_table("reviews")

    op.drop_index("ix_order_events_order_id_created_at", table_name="order_events")
    op.drop_table("order_events")

    op.drop_index("uq_order_assignments_active_master", table_name="order_assignments")
    op.drop_index("uq_order_assignments_active_order", table_name="order_assignments")
    op.drop_table("order_assignments")

    op.drop_index("ix_order_offers_status_expires_at", table_name="order_offers")
    op.drop_table("order_offers")

    op.drop_index("ix_orders_next_master_action_due_at", table_name="orders")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_table("orders")

    op.drop_table("master_service_areas")
    op.drop_table("master_categories")
    op.drop_table("master_profiles")
    op.drop_table("client_profiles")
    op.drop_table("telegram_accounts")
    op.drop_table("service_areas")
    op.drop_table("service_categories")
    op.drop_table("users")

    bind = op.get_bind()
    for enum_type in (
        outbound_event_status,
        review_moderation_status,
        order_assignment_status,
        order_offer_status,
        order_status,
        master_availability_status,
        master_lifecycle_status,
    ):
        enum_type.drop(bind, checkfirst=True)
