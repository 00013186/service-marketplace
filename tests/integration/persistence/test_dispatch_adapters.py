from __future__ import annotations

import pytest

from service_marketplace.modules.dispatch.application.dto import AssignmentCreation, OfferCreation
from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus
from service_marketplace.modules.dispatch.persistence.assignment_store import SqlAlchemyAssignmentStore
from service_marketplace.modules.dispatch.persistence.offer_store import SqlAlchemyOfferStore
from service_marketplace.modules.orders.domain.enums import OrderStatus


@pytest.mark.integration
def test_offer_store_lists_and_expires_due_batches(session_factory, uow_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data(extra_master_count=1)
    extra_master_id = refs["extra_master_profile_ids"][0]
    order_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=None,
                status=OrderStatus.OPEN_FOR_OFFERS,
                description="Pipe repair",
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.commit()

    offer_store = SqlAlchemyOfferStore(session_factory)
    with uow_factory() as uow:
        offers = offer_store.create_offers(
            uow,
            (
                OfferCreation(
                    order_id=order_id,
                    master_profile_id=refs["master_profile_id"],
                    dispatch_batch_no=1,
                    offered_at=utc_now,
                    expires_at=utc_now,
                ),
                OfferCreation(
                    order_id=order_id,
                    master_profile_id=extra_master_id,
                    dispatch_batch_no=1,
                    offered_at=utc_now,
                    expires_at=utc_now,
                ),
            ),
        )
        uow.commit()

    due_batches = offer_store.list_due_batches(None, due_before=utc_now, limit=10)
    assert len(due_batches) == 1
    assert due_batches[0].order_id == order_id

    with uow_factory() as uow:
        expired = offer_store.expire_due_batch(
            uow,
            order_id=order_id,
            dispatch_batch_no=1,
            due_before=utc_now,
            expired_at=utc_now,
        )
        uow.commit()

    assert {item.status for item in expired} == {OrderOfferStatus.EXPIRED}
    assert {item.id for item in expired} == {offer.id for offer in offers}


@pytest.mark.integration
def test_assignment_store_creates_and_revokes_active_assignment(session_factory, uow_factory, tables, seed_reference_data, utc_now):
    refs = seed_reference_data()
    order_id = __import__("uuid").uuid4()
    with session_factory() as session:
        session.execute(
            tables["orders"].insert().values(
                id=order_id,
                client_profile_id=refs["client_profile_id"],
                service_category_id=refs["service_category_id"],
                service_area_id=refs["service_area_id"],
                assigned_master_profile_id=refs["master_profile_id"],
                status=OrderStatus.ASSIGNED,
                description="Assigned order",
                created_at=utc_now,
                updated_at=utc_now,
            )
        )
        session.commit()

    store = SqlAlchemyAssignmentStore(session_factory)
    with uow_factory() as uow:
        assignment = store.create(
            uow,
            AssignmentCreation(
                order_id=order_id,
                master_profile_id=refs["master_profile_id"],
                assigned_at=utc_now,
                status=OrderAssignmentStatus.ACTIVE,
            ),
        )
        uow.commit()

    active = store.get_active_by_order(None, order_id)
    assert active is not None
    assert active.id == assignment.id

    with uow_factory() as uow:
        revoked = store.revoke(
            uow,
            assignment.id,
            revoked_at=utc_now,
            revoked_reason="integration-test",
        )
        uow.commit()

    assert revoked.status is OrderAssignmentStatus.REVOKED
    assert store.get_active_by_order(None, order_id) is None
