import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_user
from app.api.predictions.routes import router
from app.database.session import get_db
from app.core.enums.currency import Currency
from app.schemas.forecast import (
    ForecastHorizonSummary,
    ForecastHistory,
    ForecastResponse,
    MonthlyForecastResponse,
)


class ForecastRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router, prefix="/api/v1")
        self.account_id = uuid4()
        self.user_id = uuid4()
        self.client = TestClient(self.app)

    def test_forecast_endpoint_requires_authentication(self):
        response = self.client.get(
            "/api/v1/predictions/forecast",
            params={"account_id": str(self.account_id)},
        )

        self.assertEqual(response.status_code, 401)

    def test_maps_missing_account_to_not_found(self):
        self.app.dependency_overrides[get_current_user] = lambda: (
            SimpleNamespace(id=self.user_id)
        )
        self.app.dependency_overrides[get_db] = lambda: object()

        with patch(
            "app.api.predictions.routes.ForecastService"
        ) as service_class:
            service_class.return_value.get_account_forecast = AsyncMock(
                side_effect=LookupError("Account not found")
            )
            response = self.client.get(
                "/api/v1/predictions/forecast",
                params={"account_id": str(self.account_id)},
            )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Account not found")

    def test_maps_insufficient_history_to_unprocessable_entity(self):
        self.app.dependency_overrides[get_current_user] = lambda: (
            SimpleNamespace(id=self.user_id)
        )
        self.app.dependency_overrides[get_db] = lambda: object()

        with patch(
            "app.api.predictions.routes.ForecastService"
        ) as service_class:
            service_class.return_value.get_account_forecast = AsyncMock(
                side_effect=ValueError("Insufficient monthly history")
            )
            response = self.client.get(
                "/api/v1/predictions/forecast",
                params={"account_id": str(self.account_id)},
            )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"],
            "Insufficient monthly history",
        )

    def test_returns_approved_account_and_forecast_fields(self):
        self.app.dependency_overrides[get_current_user] = lambda: (
            SimpleNamespace(id=self.user_id)
        )
        self.app.dependency_overrides[get_db] = lambda: object()
        forecast = ForecastResponse(
            account_id=self.account_id,
            account_name="Main account",
            currency=Currency.EUR,
            current_balance=5000.0,
            method="seasonal_naive_monthly",
            history=ForecastHistory(
                from_month="2024-12",
                through_month="2026-11",
                months=24,
            ),
            monthly_forecasts=[
                MonthlyForecastResponse(
                    month=f"2027-{month:02d}",
                    forecast_income=1000.0,
                    forecast_expenses=400.0,
                    forecast_net_cashflow=600.0,
                    projected_balance=5600.0,
                )
                for month in range(1, 13)
            ],
            horizon_summary=[
                ForecastHorizonSummary(
                    horizon_months=horizon,
                    forecast_income=1000.0 * horizon,
                    forecast_expenses=400.0 * horizon,
                    forecast_net_cashflow=600.0 * horizon,
                    projected_balance=5000.0 + 600.0 * horizon,
                )
                for horizon in (3, 6, 12)
            ],
        )

        with patch(
            "app.api.predictions.routes.ForecastService"
        ) as service_class:
            service_class.return_value.get_account_forecast = AsyncMock(
                return_value=forecast
            )
            response = self.client.get(
                "/api/v1/predictions/forecast",
                params={"account_id": str(self.account_id)},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["account_name"], "Main account")
        self.assertEqual(payload["current_balance"], 5000.0)
        self.assertEqual(len(payload["monthly_forecasts"]), 12)
        self.assertEqual(
            [item["horizon_months"] for item in payload["horizon_summary"]],
            [3, 6, 12],
        )


if __name__ == "__main__":
    unittest.main()
