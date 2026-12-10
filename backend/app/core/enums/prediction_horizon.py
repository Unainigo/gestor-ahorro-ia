from enum import Enum


class PredictionHorizon(str, Enum):
    """
    Horizonte temporal de una predicción financiera.

    3m  = 3 meses
    6m  = 6 meses
    12m = 12 meses
    """

    THREE_MONTHS = "3m"

    SIX_MONTHS = "6m"

    TWELVE_MONTHS = "12m"