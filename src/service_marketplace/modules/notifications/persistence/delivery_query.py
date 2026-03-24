"""Read-only delivery query adapter for outbound notifications."""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.db.sqlalchemy_uow import require_session
from service_marketplace.db.uow import UnitOfWork
from service_marketplace.modules.notifications.application.dto import NotificationDeliveryInstruction, OutboundEventSnapshot
from service_marketplace.modules.notifications.domain.errors import (
    NotificationRecipientNotFoundError,
    UnsupportedOutboundEventError,
)


class SqlAlchemyNotificationDeliveryQuery:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._telegram_accounts = Base.metadata.tables["telegram_accounts"]
        self._client_profiles = Base.metadata.tables["client_profiles"]
        self._master_profiles = Base.metadata.tables["master_profiles"]
        self._orders = Base.metadata.tables["orders"]
        self._order_offers = Base.metadata.tables["order_offers"]
        self._service_categories = Base.metadata.tables["service_categories"]
        self._service_areas = Base.metadata.tables["service_areas"]

    def build_delivery(
        self,
        event: OutboundEventSnapshot,
        *,
        uow: UnitOfWork | None = None,
    ) -> NotificationDeliveryInstruction:
        if uow is None:
            with self._session_factory() as session:
                chat_id = self._resolve_chat_id(session, event.recipient_ref)
                text = self._build_text(session, event)
        else:
            session = require_session(uow)
            chat_id = self._resolve_chat_id(session, event.recipient_ref)
            text = self._build_text(session, event)
        return NotificationDeliveryInstruction(
            outbound_event_id=event.id,
            channel=event.channel,
            chat_id=chat_id,
            text=text,
        )

    def _resolve_chat_id(self, session: Session, recipient_ref: str) -> int:
        recipient_kind, separator, raw_identifier = recipient_ref.partition(":")
        if not separator:
            raise NotificationRecipientNotFoundError(f"Unsupported recipient_ref format: {recipient_ref}")
        try:
            recipient_id = UUID(raw_identifier)
        except ValueError as error:
            raise NotificationRecipientNotFoundError(f"Invalid recipient_ref identifier: {recipient_ref}") from error

        if recipient_kind == "master_profile":
            stmt = (
                sa.select(self._telegram_accounts.c.telegram_chat_id)
                .select_from(
                    self._master_profiles.join(
                        self._telegram_accounts,
                        self._telegram_accounts.c.user_id == self._master_profiles.c.user_id,
                    )
                )
                .where(self._master_profiles.c.id == recipient_id)
                .limit(1)
            )
        elif recipient_kind == "client_profile":
            stmt = (
                sa.select(self._telegram_accounts.c.telegram_chat_id)
                .select_from(
                    self._client_profiles.join(
                        self._telegram_accounts,
                        self._telegram_accounts.c.user_id == self._client_profiles.c.user_id,
                    )
                )
                .where(self._client_profiles.c.id == recipient_id)
                .limit(1)
            )
        else:
            raise NotificationRecipientNotFoundError(f"Unsupported recipient_ref target: {recipient_ref}")

        chat_id = session.execute(stmt).scalar_one_or_none()
        if chat_id is None:
            raise NotificationRecipientNotFoundError(f"Telegram chat is not configured for {recipient_ref}.")
        return int(chat_id)

    def _build_text(self, session: Session, event: OutboundEventSnapshot) -> str:
        if event.event_type == "dispatch.offer_created":
            return self._build_dispatch_offer_text(session, event)
        if event.event_type == "penalty.applied":
            return self._build_penalty_text(event, heading="Penalty applied")
        if event.event_type == "penalty.inactivity_applied":
            return self._build_penalty_text(event, heading="Inactivity penalty applied")
        if event.event_type == "review.submitted":
            return self._build_review_text(event, heading="New review received")
        if event.event_type == "review.edited":
            return self._build_review_text(event, heading="Review updated")
        raise UnsupportedOutboundEventError(f"Unsupported outbound event type: {event.event_type}")

    def _build_dispatch_offer_text(self, session: Session, event: OutboundEventSnapshot) -> str:
        try:
            offer_id = UUID(event.aggregate_id or "")
        except ValueError as error:
            raise UnsupportedOutboundEventError(
                f"dispatch.offer_created is missing a valid aggregate_id: {event.aggregate_id}"
            ) from error

        stmt = (
            sa.select(
                self._orders.c.id.label("order_id"),
                self._orders.c.description,
                self._order_offers.c.expires_at,
                self._service_categories.c.name.label("service_category_name"),
                self._service_areas.c.city_name,
                self._service_areas.c.district_name,
            )
            .select_from(
                self._order_offers.join(self._orders, self._orders.c.id == self._order_offers.c.order_id)
                .join(self._service_categories, self._service_categories.c.id == self._orders.c.service_category_id)
                .join(self._service_areas, self._service_areas.c.id == self._orders.c.service_area_id)
            )
            .where(self._order_offers.c.id == offer_id)
            .limit(1)
        )
        row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            raise UnsupportedOutboundEventError(f"Dispatch offer context not found for {event.aggregate_id}")
        area_name = f"{row['city_name']} - {row['district_name']}"
        description = self._preview(str(row['description']))
        return "\n".join(
            (
                "New order offer available",
                f"Category: {row['service_category_name']}",
                f"Area: {area_name}",
                f"Order: {description}",
                f"Respond before: {row['expires_at'].isoformat()}",
            )
        )

    def _build_penalty_text(self, event: OutboundEventSnapshot, *, heading: str) -> str:
        order_id = event.payload.get("order_id")
        rule_code = event.payload.get("rule_code")
        lines = [heading]
        if order_id:
            lines.append(f"Order: {order_id}")
        if rule_code:
            lines.append(f"Rule: {rule_code}")
        return "\n".join(lines)

    def _build_review_text(self, event: OutboundEventSnapshot, *, heading: str) -> str:
        lines = [heading]
        order_id = event.payload.get("order_id")
        review_id = event.payload.get("review_id") or event.aggregate_id
        if order_id:
            lines.append(f"Order: {order_id}")
        if review_id:
            lines.append(f"Review: {review_id}")
        return "\n".join(lines)

    @staticmethod
    def _preview(description: str, *, limit: int = 96) -> str:
        compact = " ".join(description.split())
        if len(compact) <= limit:
            return compact
        return f"{compact[: limit - 3]}..."
