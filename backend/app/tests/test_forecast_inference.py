from datetime import date
from decimal import Decimal
import unittest

from app.ml.forecasting.inference import (
    MonthlyCashflow,
    seasonal_naive_monthly_forecast,
)


def add_months(month: date, offset: int) -> date:
    month_index = month.year * 12 + month.month - 1 + offset
    year, zero_based_month = divmod(month_index, 12)
    return date(year, zero_based_month + 1, 1)


class SeasonalNaiveForecastTests(unittest.TestCase):
    def setUp(self):
        self.history = [
            MonthlyCashflow(
                month=add_months(date(2024, 12, 1), offset),
                income=Decimal(1000 + offset),
                expenses=Decimal(400 + offset),
            )
            for offset in range(24)
        ]

    def test_forecasts_twelve_months_from_same_month_last_year(self):
        forecasts = seasonal_naive_monthly_forecast(
            self.history,
            date(2027, 1, 1),
        )

        self.assertEqual(len(forecasts), 12)
        self.assertEqual(forecasts[0].month, date(2027, 1, 1))
        self.assertEqual(forecasts[0].income, Decimal("1013"))
        self.assertEqual(forecasts[0].expenses, Decimal("413"))
        self.assertEqual(
            forecasts[0].net_cashflow,
            Decimal("600"),
        )

    def test_uses_latest_complete_same_calendar_month_when_prior_year_missing(
        self,
    ):
        forecasts = seasonal_naive_monthly_forecast(
            self.history,
            date(2027, 1, 1),
        )

        december_forecast = forecasts[-1]
        self.assertEqual(december_forecast.month, date(2027, 12, 1))
        self.assertEqual(december_forecast.income, Decimal("1012"))
        self.assertEqual(december_forecast.expenses, Decimal("412"))

    def test_rejects_insufficient_or_nonconsecutive_history(self):
        with self.assertRaisesRegex(ValueError, "24 consecutive"):
            seasonal_naive_monthly_forecast(
                self.history[:-1],
                date(2027, 1, 1),
            )

        with self.assertRaisesRegex(ValueError, "24 consecutive"):
            seasonal_naive_monthly_forecast(
                [*self.history[:5], *self.history[6:]],
                date(2027, 1, 1),
            )


if __name__ == "__main__":
    unittest.main()
