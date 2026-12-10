from enum import Enum


class ModelType(str, Enum):

    CLASSIFICATION = "classification"

    FORECASTING = "forecasting"

    RECOMMENDATION = "recommendation"