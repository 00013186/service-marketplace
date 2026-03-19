from enum import StrEnum


class OrderStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    OPEN_FOR_OFFERS = "open_for_offers"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    WAITING_CLIENT_CONFIRMATION = "waiting_client_confirmation"
    COMPLETED = "completed"
    CANCELED = "canceled"
    EXPIRED = "expired"
