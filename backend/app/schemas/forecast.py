from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.enums.currency import Currency


class ForecastHistory(BaseModel):
    from_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    through_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    months: int = Field(ge=24)


class MonthlyForecastResponse(BaseModel):
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    forecast_income: float
    forecast_expenses: float
    forecast_net_cashflow: float
    projected_balance: float


class ForecastHorizonSummary(BaseModel):
    horizon_months: Literal[3, 6, 12]
    forecast_income: float
    forecast_expenses: float
    forecast_net_cashflow: float
    projected_balance: float


class ForecastResponse(BaseModel):
    account_id: UUID
    account_name: str
    currency: Currency
    current_balance: float
    method: Literal["seasonal_naive_monthly"]
    history: ForecastHistory
    monthly_forecasts: list[MonthlyForecastResponse] = Field(
        min_length=12,
        max_length=12,
    )
    horizon_summary: list[ForecastHorizonSummary] = Field(
        min_length=3,
        max_length=3,
    )
