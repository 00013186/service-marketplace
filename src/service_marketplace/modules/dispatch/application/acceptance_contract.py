"""Canonical acceptance contract for race-safe order claiming."""

from __future__ import annotations

from dataclasses import dataclass

from service_marketplace.modules.dispatch.domain.enums import OrderAssignmentStatus, OrderOfferStatus


@dataclass(frozen=True, slots=True)
class AcceptanceContract:
    required_order_status: str = "open_for_offers"
    required_offer_status: OrderOfferStatus = OrderOfferStatus.PENDING
    winning_assignment_status: OrderAssignmentStatus = OrderAssignmentStatus.ACTIVE
    losing_offer_status: OrderOfferStatus = OrderOfferStatus.CLOSED
    requires_single_transaction: bool = True
    requires_order_lock: bool = True
    requires_offer_lock: bool = True
    recheck_order_state_in_transaction: bool = True
    recheck_offer_state_in_transaction: bool = True
    recheck_offer_ownership_in_transaction: bool = True
    recheck_master_eligibility_in_transaction: bool = True
    recheck_master_capacity_in_transaction: bool = True
    rely_on_unique_active_assignment_per_order: bool = True
    rely_on_unique_active_assignment_per_master: bool = True
    close_other_offers_after_winner: bool = True


DEFAULT_ACCEPTANCE_CONTRACT = AcceptanceContract()
