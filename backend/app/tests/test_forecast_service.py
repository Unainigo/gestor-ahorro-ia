import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock
from uuid import uuid4

from app.core.enums.currency import Currency
from app.services.forecast_service import ForecastService


def add_months(month: date, offset: int) -> date:
    month_index = month.year * 12 + month.month - 1 + offset
    year, zero_based_month = divmod(month_index, 12)
    return date(year, zero_based_month + 1, 1)


class ForecastServiceTests(unittest.TestCase):
    def setUp(self):
        self.account_id = uuid4()
        self.user_id = uuid4()
        self.account = SimpleNamespace(
            id=self.account_id,
            name="Main account",
            currency=Currency.EUR,
            current_balance=Decimal("5000.00"),
        )
        self.history_rows = [
            {
                "month": add_months(date(2024, 12, 1), offset),
                "income": Decimal(1000 + offset),
                "expenses": Decimal(400 + offset),
                "net_cashflow": Decimal("600.00"),
            }
            for offset in range(24)
        ]
        self.service = ForecastService(object())
        self.service.account_repository.get_by_id = AsyncMock(
            return_value=self.account
        )
        self.service.transaction_repository.get_monthly_cashflows_by_account = (
            AsyncMock(return_value=self.history_rows)
        )

    def test_builds_payload_with_account_fields_and_all_horizons(self):
        response = asyncio.run(
            self.service.get_account_forecast(
                self.account_id,
                self.user_id,
                as_of=date(2026, 12, 8),
            )
        )

        self.assertEqual(response.account_id, self.account_id)
        self.assertEqual(response.account_name, "Main account")
        self.assertEqual(response.current_balance, 5000.0)
        self.assertEqual(response.method, "seasonal_naive_monthly")
        self.assertEqual(response.history.months, 24)
        self.assertEqual(response.monthly_forecasts[0].month, "2027-01")
        self.assertEqual(
            [item.horizon_months for item in response.horizon_summary],
            [3, 6, 12],
        )
        self.assertEqual(
            response.horizon_summary[0].projected_balance,
            6800.0,
        )
        self.service.account_repository.get_by_id.assert_awaited_once_with(
            self.account_id,
            self.user_id,
        )

    def test_rejects_account_not_owned_by_current_user(self):
        self.service.account_repository.get_by_id = AsyncMock(
            return_value=None
        )

        with self.assertRaisesRegex(LookupError, "Account not found"):
            asyncio.run(
                self.service.get_account_forecast(
                    self.account_id,
                    self.user_id,
                    as_of=date(2026, 12, 8),
                )
            )

        (
            self.service.transaction_repository
            .get_monthly_cashflows_by_account
            .assert_not_awaited()
        )

    def test_rejects_history_missing_the_latest_complete_month(self):
        self.service.transaction_repository.get_monthly_cashflows_by_account = (
            AsyncMock(return_value=self.history_rows[:-1])
        )

        with self.assertRaisesRegex(ValueError, "24 complete consecutive"):
            asyncio.run(
                self.service.get_account_forecast(
                    self.account_id,
                    self.user_id,
                    as_of=date(2026, 12, 8),
                )
            )


if __name__ == "__main__":
    unittest.main()
