"""Read-only transport query adapter for the Telegram gateway."""

from __future__ import annotations

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session, sessionmaker

from service_marketplace.db import model_registry as _model_registry  # noqa: F401
from service_marketplace.db.base import Base
from service_marketplace.modules.telegram_gateway.application.dto import (
    CatalogOption,
    ClientOrderStatusView,
    MasterOfferDetail,
    MasterOfferSummary,
    ServiceAreaOption,
    TelegramActorContext,
)


class SqlAlchemyTelegramQueryStore:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._telegram_accounts = Base.metadata.tables["telegram_accounts"]
        self._client_profiles = Base.metadata.tables["client_profiles"]
        self._master_profiles = Base.metadata.tables["master_profiles"]
        self._service_categories = Base.metadata.tables["service_categories"]
        self._service_areas = Base.metadata.tables["service_areas"]
        self._orders = Base.metadata.tables["orders"]
        self._order_offers = Base.metadata.tables["order_offers"]

    def resolve_actor(self, *, telegram_user_id: int, chat_id: int | None) -> TelegramActorContext | None:
        stmt = (
            sa.select(
                self._telegram_accounts.c.user_id.label("user_id"),
                self._telegram_accounts.c.telegram_user_id,
                self._telegram_accounts.c.telegram_chat_id,
                self._telegram_accounts.c.username,
                self._telegram_accounts.c.first_name,
                self._telegram_accounts.c.last_name,
                self._client_profiles.c.id.label("client_profile_id"),
                self._master_profiles.c.id.label("master_profile_id"),
            )
            .select_from(
                self._telegram_accounts.outerjoin(
                    self._client_profiles,
                    self._client_profiles.c.user_id == self._telegram_accounts.c.user_id,
                ).outerjoin(
                    self._master_profiles,
                    self._master_profiles.c.user_id == self._telegram_accounts.c.user_id,
                )
            )
            .where(self._telegram_accounts.c.telegram_user_id == telegram_user_id)
            .limit(1)
        )
        with self._session_factory() as session:
            row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return TelegramActorContext(
            telegram_user_id=telegram_user_id,
            chat_id=chat_id or row["telegram_chat_id"],
            user_id=row["user_id"],
            client_profile_id=row["client_profile_id"],
            master_profile_id=row["master_profile_id"],
            display_name=self._build_display_name(row),
        )

    def list_service_categories(self) -> tuple[CatalogOption, ...]:
        child = self._service_categories.alias("child_categories")
        stmt = (
            sa.select(
                self._service_categories.c.id,
                self._service_categories.c.slug,
                self._service_categories.c.name,
            )
            .where(self._service_categories.c.is_active.is_(True))
            .where(
                ~sa.exists(
                    sa.select(child.c.id).where(child.c.parent_id == self._service_categories.c.id)
                )
            )
            .order_by(self._service_categories.c.sort_order.asc(), self._service_categories.c.name.asc())
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            CatalogOption(id=row["id"], slug=row["slug"], name=row["name"])
            for row in rows
        )

    def list_service_areas(self) -> tuple[ServiceAreaOption, ...]:
        stmt = (
            sa.select(
                self._service_areas.c.id,
                self._service_areas.c.slug,
                self._service_areas.c.city_name,
                self._service_areas.c.district_name,
            )
            .where(self._service_areas.c.is_active.is_(True))
            .order_by(self._service_areas.c.city_name.asc(), self._service_areas.c.district_name.asc())
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            ServiceAreaOption(
                id=row["id"],
                slug=row["slug"],
                city_name=row["city_name"],
                district_name=row["district_name"],
            )
            for row in rows
        )

    def get_service_category(self, service_category_id: UUID) -> CatalogOption | None:
        stmt = (
            sa.select(
                self._service_categories.c.id,
                self._service_categories.c.slug,
                self._service_categories.c.name,
            )
            .where(self._service_categories.c.id == service_category_id)
            .where(self._service_categories.c.is_active.is_(True))
            .limit(1)
        )
        with self._session_factory() as session:
            row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return CatalogOption(id=row["id"], slug=row["slug"], name=row["name"])

    def get_service_area(self, service_area_id: UUID) -> ServiceAreaOption | None:
        stmt = (
            sa.select(
                self._service_areas.c.id,
                self._service_areas.c.slug,
                self._service_areas.c.city_name,
                self._service_areas.c.district_name,
            )
            .where(self._service_areas.c.id == service_area_id)
            .where(self._service_areas.c.is_active.is_(True))
            .limit(1)
        )
        with self._session_factory() as session:
            row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return ServiceAreaOption(
            id=row["id"],
            slug=row["slug"],
            city_name=row["city_name"],
            district_name=row["district_name"],
        )

    def get_client_latest_order_status(self, client_profile_id: UUID) -> ClientOrderStatusView | None:
        categories = self._service_categories.alias("service_categories_for_order")
        areas = self._service_areas.alias("service_areas_for_order")
        masters = self._master_profiles.alias("assigned_master_profiles")
        stmt = (
            sa.select(
                self._orders.c.id.label("order_id"),
                self._orders.c.status,
                self._orders.c.description,
                self._orders.c.budget_note,
                self._orders.c.address_text,
                self._orders.c.next_master_action_due_at,
                self._orders.c.updated_at,
                categories.c.name.label("service_category_name"),
                areas.c.city_name.label("city_name"),
                areas.c.district_name.label("district_name"),
                masters.c.public_display_name.label("assigned_master_name"),
            )
            .select_from(
                self._orders.join(categories, categories.c.id == self._orders.c.service_category_id)
                .join(areas, areas.c.id == self._orders.c.service_area_id)
                .outerjoin(masters, masters.c.id == self._orders.c.assigned_master_profile_id)
            )
            .where(self._orders.c.client_profile_id == client_profile_id)
            .order_by(self._orders.c.updated_at.desc(), self._orders.c.created_at.desc())
            .limit(1)
        )
        with self._session_factory() as session:
            row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return ClientOrderStatusView(
            order_id=row["order_id"],
            status=self._enum_value(row["status"]),
            service_category_name=row["service_category_name"],
            service_area_name=f"{row['city_name']} - {row['district_name']}",
            description=row["description"],
            budget_note=row["budget_note"],
            address_text=row["address_text"],
            assigned_master_name=row["assigned_master_name"],
            next_master_action_due_at=row["next_master_action_due_at"],
            updated_at=row["updated_at"],
        )

    def list_master_pending_offers(self, master_profile_id: UUID) -> tuple[MasterOfferSummary, ...]:
        categories = self._service_categories.alias("service_categories_for_offer")
        areas = self._service_areas.alias("service_areas_for_offer")
        stmt = (
            sa.select(
                self._order_offers.c.id.label("offer_id"),
                self._order_offers.c.order_id,
                self._order_offers.c.offered_at,
                self._order_offers.c.expires_at,
                self._order_offers.c.status,
                self._orders.c.description,
                categories.c.name.label("service_category_name"),
                areas.c.city_name.label("city_name"),
                areas.c.district_name.label("district_name"),
            )
            .select_from(
                self._order_offers.join(self._orders, self._orders.c.id == self._order_offers.c.order_id)
                .join(categories, categories.c.id == self._orders.c.service_category_id)
                .join(areas, areas.c.id == self._orders.c.service_area_id)
            )
            .where(self._order_offers.c.master_profile_id == master_profile_id)
            .where(self._order_offers.c.status == "pending")
            .order_by(self._order_offers.c.offered_at.desc())
        )
        with self._session_factory() as session:
            rows = session.execute(stmt).mappings().all()
        return tuple(
            MasterOfferSummary(
                offer_id=row["offer_id"],
                order_id=row["order_id"],
                service_category_name=row["service_category_name"],
                service_area_name=f"{row['city_name']} - {row['district_name']}",
                description_preview=self._preview(row["description"]),
                offered_at=row["offered_at"],
                expires_at=row["expires_at"],
                status=self._enum_value(row["status"]),
            )
            for row in rows
        )

    def get_master_offer(self, *, master_profile_id: UUID, offer_id: UUID) -> MasterOfferDetail | None:
        categories = self._service_categories.alias("service_categories_for_offer_detail")
        areas = self._service_areas.alias("service_areas_for_offer_detail")
        stmt = (
            sa.select(
                self._order_offers.c.id.label("offer_id"),
                self._order_offers.c.order_id,
                self._order_offers.c.offered_at,
                self._order_offers.c.expires_at,
                self._order_offers.c.status.label("offer_status"),
                self._orders.c.status.label("order_status"),
                self._orders.c.description,
                self._orders.c.budget_note,
                self._orders.c.address_text,
                categories.c.name.label("service_category_name"),
                areas.c.city_name.label("city_name"),
                areas.c.district_name.label("district_name"),
            )
            .select_from(
                self._order_offers.join(self._orders, self._orders.c.id == self._order_offers.c.order_id)
                .join(categories, categories.c.id == self._orders.c.service_category_id)
                .join(areas, areas.c.id == self._orders.c.service_area_id)
            )
            .where(self._order_offers.c.id == offer_id)
            .where(self._order_offers.c.master_profile_id == master_profile_id)
            .limit(1)
        )
        with self._session_factory() as session:
            row = session.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return MasterOfferDetail(
            offer_id=row["offer_id"],
            order_id=row["order_id"],
            service_category_name=row["service_category_name"],
            service_area_name=f"{row['city_name']} - {row['district_name']}",
            description=row["description"],
            budget_note=row["budget_note"],
            address_text=row["address_text"],
            offered_at=row["offered_at"],
            expires_at=row["expires_at"],
            offer_status=self._enum_value(row["offer_status"]),
            order_status=self._enum_value(row["order_status"]),
        )

    @staticmethod
    def _build_display_name(row) -> str:
        if row["username"]:
            return f"@{row['username']}"
        names = [part for part in (row["first_name"], row["last_name"]) if part]
        if names:
            return " ".join(names)
        return str(row["telegram_user_id"])

    @staticmethod
    def _enum_value(value: object) -> str:
        return str(getattr(value, "value", value))

    @staticmethod
    def _preview(description: str, *, limit: int = 72) -> str:
        compact = " ".join(description.split())
        if len(compact) <= limit:
            return compact
        return f"{compact[: limit - 3]}..."