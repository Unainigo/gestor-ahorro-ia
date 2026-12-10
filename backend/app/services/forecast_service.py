from datetime import date
from decimal import Decimal
from decimal import ROUND_HALF_UP
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ml.forecasting.inference import (
    MonthlyCashflow,
    seasonal_naive_monthly_forecast,
)
from app.repositories.account_repository import AccountRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.forecast import (
    ForecastHorizonSummary,
    ForecastHistory,
    ForecastResponse,
    MonthlyForecastResponse,
)

CENT = Decimal("0.01")
FORECAST_HORIZONS = (3, 6, 12)


def _add_months(month: date, offset: int) -> date:
    month_index = month.year * 12 + month.month - 1 + offset
    year, zero_based_month = divmod(month_index, 12)
    return date(year, zero_based_month + 1, 1)


def _month_string(month: date) -> str:
    return month.strftime("%Y-%m")


def _as_json_amount(amount: Decimal) -> float:
    return float(amount.quantize(CENT, rounding=ROUND_HALF_UP))


class ForecastService:
    def __init__(self, db: AsyncSession):
        self.account_repository = AccountRepository(db)
        self.transaction_repository = TransactionRepository(db)

    async def get_account_forecast(
        self,
        account_id: UUID,
        user_id: UUID,
        as_of: date | None = None,
    ) -> ForecastResponse:
        account = await self.account_repository.get_by_id(
            account_id,
            user_id,
        )
        if account is None:
            raise LookupError("Account not found")

        reference_date = as_of or date.today()
        current_month = date(reference_date.year, reference_date.month, 1)
        last_complete_month = _add_months(current_month, -1)
        before_date = current_month
        rows = (
            await self.transaction_repository
            .get_monthly_cashflows_by_account(
                account_id,
                before_date,
            )
        )

        observations_by_month = {
            row["month"]: MonthlyCashflow(
                month=row["month"],
                income=Decimal(row["income"]),
                expenses=Decimal(row["expenses"]),
            )
            for row in rows
        }

        history = []
        month = last_complete_month
        while month in observations_by_month:
            history.append(observations_by_month[month])
            month = _add_months(month, -1)

        if len(history) < 24:
            raise ValueError(
                "At least 24 complete consecutive months through "
                f"{_month_string(last_complete_month)} are required."
            )
        history.reverse()

        first_forecast_month = _add_months(current_month, 1)
        monthly_forecasts = seasonal_naive_monthly_forecast(
            history,
            first_forecast_month,
            months=12,
        )

        current_balance = Decimal(account.current_balance).quantize(
            CENT,
            rounding=ROUND_HALF_UP,
        )
        projected_balance = current_balance
        monthly_responses = []
        balances_by_horizon = {}
        for index, forecast in enumerate(monthly_forecasts, start=1):
            projected_balance = (
                projected_balance + forecast.net_cashflow
            ).quantize(CENT, rounding=ROUND_HALF_UP)
            monthly_responses.append(
                MonthlyForecastResponse(
                    month=_month_string(forecast.month),
                    forecast_income=_as_json_amount(forecast.income),
                    forecast_expenses=_as_json_amount(forecast.expenses),
                    forecast_net_cashflow=_as_json_amount(
                        forecast.net_cashflow
                    ),
                    projected_balance=_as_json_amount(projected_balance),
                )
            )
            balances_by_horizon[index] = projected_balance

        horizon_summaries = []
        for horizon in FORECAST_HORIZONS:
            period_forecasts = monthly_forecasts[:horizon]
            horizon_summaries.append(
                ForecastHorizonSummary(
                    horizon_months=horizon,
                    forecast_income=_as_json_amount(
                        sum(
                            (item.income for item in period_forecasts),
                            start=Decimal("0.00"),
                        )
                    ),
                    forecast_expenses=_as_json_amount(
                        sum(
                            (item.expenses for item in period_forecasts),
                            start=Decimal("0.00"),
                        )
                    ),
                    forecast_net_cashflow=_as_json_amount(
                        sum(
                            (
                                item.net_cashflow
                                for item in period_forecasts
                            ),
                            start=Decimal("0.00"),
                        )
                    ),
                    projected_balance=_as_json_amount(
                        balances_by_horizon[horizon]
                    ),
                )
            )

        return ForecastResponse(
            account_id=account.id,
            account_name=account.name,
            currency=account.currency,
            current_balance=_as_json_amount(current_balance),
            method="seasonal_naive_monthly",
            history=ForecastHistory(
                from_month=_month_string(history[0].month),
                through_month=_month_string(history[-1].month),
                months=len(history),
            ),
            monthly_forecasts=monthly_responses,
            horizon_summary=horizon_summaries,
        )
