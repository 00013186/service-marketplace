from enum import StrEnum


class MeaningfulMasterAction(StrEnum):
    CONTACTED_CLIENT = "contacted_client"
    ON_THE_WAY = "on_the_way"
    IN_PROGRESS = "in_progress"
    WAITING_CLIENT_CONFIRMATION = "waiting_client_confirmation"
