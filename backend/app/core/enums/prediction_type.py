from enum import Enum


class PredictionType(str, Enum):

    SAVINGS_FORECAST = "savings_forecast"

    CASHFLOW_FORECAST = "cashflow_forecast"

    EXPENSE_FORECAST = "expense_forecast"