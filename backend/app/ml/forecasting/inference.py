from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class MonthlyCashflow:
    month: date
    income: Decimal
    expenses: Decimal


@dataclass(frozen=True)
class MonthlyForecast:
    month: date
    income: Decimal
    expenses: Decimal
    net_cashflow: Decimal


def _add_months(month: date, offset: int) -> date:
    month_index = month.year * 12 + month.month - 1 + offset
    year, zero_based_month = divmod(month_index, 12)
    return date(year, zero_based_month + 1, 1)


def seasonal_naive_monthly_forecast(
    history: list[MonthlyCashflow],
    first_forecast_month: date,
    months: int = 12,
) -> list[MonthlyForecast]:
    if months < 1:
        raise ValueError("Forecast horizon must be at least one month.")
    if len(history) < 24:
        raise ValueError(
            "At least 24 consecutive complete months are required."
        )
    if first_forecast_month.day != 1:
        raise ValueError("Forecast months must start on the first day.")

    history_by_month = {
        observation.month: observation
        for observation in history
    }
    if len(history_by_month) != len(history):
        raise ValueError("Historical months must not contain duplicates.")

    ordered_months = sorted(history_by_month)
    if any(month.day != 1 for month in ordered_months):
        raise ValueError("Historical periods must be calendar months.")
    if any(
        _add_months(previous, 1) != current
        for previous, current in zip(ordered_months, ordered_months[1:])
    ):
        raise ValueError(
            "At least 24 consecutive complete months are required."
        )
    if ordered_months[-1] >= first_forecast_month:
        raise ValueError(
            "Forecast periods must follow the historical observations."
        )

    forecasts = []
    for offset in range(months):
        forecast_month = _add_months(first_forecast_month, offset)
        prior_year_month = _add_months(forecast_month, -12)
        source = history_by_month.get(prior_year_month)
        if source is None:
            # Use the latest complete observation for that calendar month.
            source = max(
                (
                    observation
                    for observation in history
                    if observation.month.month == forecast_month.month
                    and observation.month < forecast_month
                ),
                key=lambda observation: observation.month,
                default=None,
            )
        if source is None:
            raise ValueError(
                "No complete historical observation exists for forecast "
                f"month {forecast_month:%Y-%m}."
            )

        forecasts.append(
            MonthlyForecast(
                month=forecast_month,
                income=source.income,
                expenses=source.expenses,
                net_cashflow=source.income - source.expenses,
            )
        )

    return forecasts
