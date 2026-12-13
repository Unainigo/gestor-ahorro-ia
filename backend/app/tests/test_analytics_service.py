import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from sqlalchemy.dialects import postgresql

from app.core.enums.category_type import CategoryType
from app.core.enums.currency import Currency
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics_service import AnalyticsService


class AnalyticsServiceTests(unittest.IsolatedAsyncioTestCase):
    def _service(
        self,
        accounts,
        latest_rows=None,
        aggregate_rows=None,
        manual_metrics=None,
    ):
        with (
            patch("app.services.analytics_service.AccountRepository") as account_cls,
            patch(
                "app.services.analytics_service.TransactionRepository"
            ) as transaction_cls,
        ):
            service = AnalyticsService(object())

        service.account_repository.get_all_by_user = AsyncMock(
            return_value=accounts
        )
        service.transaction_repository.get_recommendation_latest_month_by_currency = (
            AsyncMock(return_value=latest_rows or [])
        )
        service.transaction_repository.get_recommendation_aggregates = (
            AsyncMock(return_value=aggregate_rows or [])
        )
        service.transaction_repository.get_manual_intervention_metrics = (
            AsyncMock(
                return_value=manual_metrics
                or {
                    "imported_movements": 0,
                    "automatically_classified_movements": 0,
                    "pending_review_movements": 0,
                    "manually_corrected_movements": 0,
                    "manual_intervention_movements": 0,
                }
            )
        )
        return service

    @staticmethod
    def _account(
        currency=Currency.EUR,
        *,
        active=True,
        deleted_at=None,
    ):
        return SimpleNamespace(
            id=uuid4(),
            currency=currency,
            is_active=active,
            deleted_at=deleted_at,
        )

    @staticmethod
    def _aggregate_row(currency=Currency.EUR, **overrides):
        row = {
            "currency": currency,
            "category_id": uuid4(),
            "training_label": "food",
            "name": "Food",
            "category_type": CategoryType.FOOD,
            "ine_code": "01",
            "ine_name": "Food category",
            "total_movements": 4,
            "categorized_movements": 4,
            "total_income": Decimal("0"),
            "total_expenses": Decimal("400"),
            "categorized_expenses": Decimal("400"),
            "category_movement_count": 4,
        }
        row.update(overrides)
        return row

    async def test_user_without_active_accounts_gets_empty_groups(self):
        service = self._service(
            [
                self._account(active=False),
                self._account(deleted_at=date(2026, 1, 1)),
            ]
        )

        result = await service.get_user_analysis(uuid4())

        self.assertEqual(result.currency_groups, [])
        service.transaction_repository.get_recommendation_latest_month_by_currency.assert_not_awaited()

    async def test_inactive_and_deleted_accounts_are_excluded_and_user_is_scoped(self):
        user_id = uuid4()
        service = self._service(
            [
                self._account(Currency.EUR),
                self._account(Currency.USD, active=False),
                self._account(Currency.GBP, deleted_at=date(2026, 1, 1)),
            ],
            latest_rows=[
                {
                    "currency": Currency.EUR,
                    "latest_date": date(2026, 3, 10),
                }
            ],
        )

        result = await service.get_user_analysis(user_id)

        service.account_repository.get_all_by_user.assert_awaited_once_with(
            user_id
        )
        service.transaction_repository.get_recommendation_latest_month_by_currency.assert_awaited_once_with(
            user_id
        )
        self.assertEqual(len(result.currency_groups), 1)
        self.assertEqual(result.currency_groups[0].currency, Currency.EUR)
        self.assertEqual(result.currency_groups[0].account_count, 1)

    async def test_multiple_accounts_and_currencies_have_separate_windows(self):
        user_id = uuid4()
        service = self._service(
            [
                self._account(Currency.EUR),
                self._account(Currency.EUR),
                self._account(Currency.USD),
            ],
            latest_rows=[
                {
                    "currency": Currency.EUR,
                    "latest_date": date(2026, 7, 18),
                },
                {
                    "currency": Currency.USD,
                    "latest_date": date(2026, 6, 2),
                },
            ],
            aggregate_rows=[
                self._aggregate_row(currency=Currency.EUR),
                self._aggregate_row(
                    currency=Currency.USD,
                    total_income=Decimal("1000"),
                    total_expenses=Decimal("200"),
                    categorized_expenses=Decimal("200"),
                ),
            ],
        )

        result = await service.get_user_analysis(user_id)
        groups = {group.currency: group for group in result.currency_groups}

        self.assertEqual(groups[Currency.EUR].account_count, 2)
        self.assertEqual(groups[Currency.USD].account_count, 1)
        self.assertEqual(groups[Currency.EUR].total_expenses, 400)
        self.assertEqual(groups[Currency.USD].total_income, 1000)
        self.assertEqual(
            groups[Currency.EUR].analysis_window.from_date,
            date(2026, 1, 1),
        )
        self.assertEqual(
            groups[Currency.EUR].analysis_window.to_date,
            date(2026, 6, 30),
        )
        self.assertEqual(
            groups[Currency.USD].analysis_window.from_date,
            date(2025, 12, 1),
        )
        self.assertEqual(
            groups[Currency.USD].analysis_window.to_date,
            date(2026, 5, 31),
        )
        service.transaction_repository.get_recommendation_aggregates.assert_awaited_once_with(
            user_id,
            {
                Currency.EUR: (date(2026, 1, 1), date(2026, 6, 30)),
                Currency.USD: (date(2025, 12, 1), date(2026, 5, 31)),
            },
        )
        self.assertIsNone(result.analysis_window.from_date)
        self.assertIsNone(result.analysis_window.to_date)

    async def test_calculates_coverage_cashflow_and_expense_categories(self):
        service = self._service(
            [self._account()],
            latest_rows=[
                {
                    "currency": Currency.EUR,
                    "latest_date": date(2026, 12, 8),
                }
            ],
            aggregate_rows=[
                self._aggregate_row(
                    total_movements=4,
                    categorized_movements=4,
                    total_income=Decimal("0"),
                    total_expenses=Decimal("400"),
                    categorized_expenses=Decimal("400"),
                    category_movement_count=4,
                ),
                self._aggregate_row(
                    category_id=None,
                    training_label=None,
                    name=None,
                    category_type=None,
                    ine_code=None,
                    ine_name=None,
                    total_movements=2,
                    categorized_movements=0,
                    total_income=Decimal("0"),
                    total_expenses=Decimal("100"),
                    categorized_expenses=Decimal("0"),
                    category_movement_count=0,
                ),
                self._aggregate_row(
                    category_id=uuid4(),
                    training_label="salary",
                    name="Salary",
                    category_type=CategoryType.INCOME,
                    total_movements=1,
                    categorized_movements=1,
                    total_income=Decimal("1000"),
                    total_expenses=Decimal("0"),
                    categorized_expenses=Decimal("0"),
                    category_movement_count=0,
                ),
            ],
        )

        result = await service.get_user_analysis(uuid4())
        group = result.currency_groups[0]

        self.assertEqual(group.total_movements, 7)
        self.assertEqual(group.categorized_movements, 5)
        self.assertEqual(group.uncategorized_movements, 2)
        self.assertEqual(group.categorization_coverage_pct, 71.43)
        self.assertEqual(group.coverage_pct, 71.43)
        self.assertEqual(group.coverage_level, "MEDIUM")
        self.assertEqual(group.total_income, 1000)
        self.assertEqual(group.total_expenses, 500)
        self.assertEqual(group.net_cashflow, 500)
        self.assertEqual(group.savings_rate_pct, 50)
        self.assertEqual(len(group.category_breakdown), 1)
        self.assertEqual(group.category_breakdown[0].training_label, "food")
        self.assertEqual(group.category_breakdown[0].amount, 400)
        self.assertEqual(group.category_breakdown[0].movement_count, 4)
        self.assertEqual(
            group.category_breakdown[0].percentage_of_categorized_expenses,
            100,
        )
        self.assertEqual(
            result.analysis_window.model_dump(by_alias=True)["from"],
            date(2026, 6, 1),
        )

    async def test_savings_rate_is_unavailable_without_positive_income(self):
        service = self._service(
            [self._account()],
            latest_rows=[
                {
                    "currency": Currency.EUR,
                    "latest_date": date(2026, 3, 1),
                }
            ],
            aggregate_rows=[
                self._aggregate_row(
                    total_income=Decimal("0"),
                    total_expenses=Decimal("50"),
                    categorized_expenses=Decimal("400"),
                    category_movement_count=4,
                )
            ],
        )

        result = await service.get_user_analysis(uuid4())

        self.assertIsNone(result.currency_groups[0].savings_rate_pct)

    def test_coverage_thresholds(self):
        self.assertEqual(AnalyticsService._coverage_level(80), "HIGH")
        self.assertEqual(AnalyticsService._coverage_level(50), "MEDIUM")
        self.assertEqual(AnalyticsService._coverage_level(49.99), "LOW")

    async def test_manual_intervention_metrics_calculate_and_deduplicate(self):
        service = self._service(
            [self._account()],
            manual_metrics={
                "imported_movements": 5,
                "automatically_classified_movements": 3,
                "pending_review_movements": 1,
                "manually_corrected_movements": 1,
                "manual_intervention_movements": 2,
            },
        )

        result = await service.get_user_analysis(uuid4())

        metrics = result.manual_intervention_metrics
        self.assertEqual(metrics.imported_movements, 5)
        self.assertEqual(metrics.automatically_classified_movements, 3)
        self.assertEqual(metrics.pending_review_movements, 1)
        self.assertEqual(metrics.manually_corrected_movements, 1)
        self.assertEqual(metrics.manual_intervention_movements, 2)
        self.assertEqual(metrics.manual_intervention_pct, 40)

    async def test_manual_intervention_metrics_return_zero_without_imports(self):
        service = self._service([self._account()])

        result = await service.get_user_analysis(uuid4())

        metrics = result.manual_intervention_metrics
        self.assertEqual(metrics.imported_movements, 0)
        self.assertEqual(metrics.automatically_classified_movements, 0)
        self.assertEqual(metrics.pending_review_movements, 0)
        self.assertEqual(metrics.manually_corrected_movements, 0)
        self.assertEqual(metrics.manual_intervention_movements, 0)
        self.assertEqual(metrics.manual_intervention_pct, 0)


class RecommendationRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_aggregate_query_scopes_user_and_excludes_income_from_spend(self):
        result = Mock()
        result.mappings.return_value.all.return_value = []
        db = Mock()
        db.execute = AsyncMock(return_value=result)
        repository = TransactionRepository(db)
        user_id = uuid4()

        await repository.get_recommendation_aggregates(
            user_id,
            {Currency.EUR: (date(2026, 1, 1), date(2026, 6, 30))},
        )

        statement = db.execute.await_args.args[0]
        compiled = statement.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        self.assertIn("accounts.user_id", sql)
        self.assertIn("accounts.is_active IS true", sql)
        self.assertIn("accounts.deleted_at IS NULL", sql)
        self.assertIn("transactions.deleted_at IS NULL", sql)
        self.assertIn("transactions.is_income IS false", sql)
        self.assertIn("transactions.category_id IS NOT NULL", sql)
        self.assertIn("categorized_expenses", sql)

    async def test_manual_intervention_query_uses_latest_event_and_user_scope(self):
        result = Mock()
        result.mappings.return_value.one.return_value = {
            "imported_movements": 4,
            "automatically_classified_movements": 2,
            "pending_review_movements": 1,
            "manually_corrected_movements": 1,
            "manual_intervention_movements": 2,
        }
        db = Mock()
        db.execute = AsyncMock(return_value=result)
        repository = TransactionRepository(db)
        user_id = uuid4()

        row = await repository.get_manual_intervention_metrics(user_id)

        statement = db.execute.await_args.args[0]
        compiled = statement.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        self.assertIn("accounts.user_id", sql)
        self.assertIn("transactions.deleted_at IS NULL", sql)
        self.assertIn("transactions.external_transaction_id IS NOT NULL", sql)
        self.assertIn("row_number()", sql)
        self.assertIn("event_rank", sql)
        self.assertIn("classification_source", sql)
        self.assertIn("review_status", sql)
        params_repr = repr(compiled.params)
        self.assertIn("RULE_ENGINE", params_repr)
        self.assertIn("ML_MODEL", params_repr)
        self.assertIn("PENDING_REVIEW", params_repr)
        self.assertIn("USER_CORRECTION", params_repr)
        self.assertEqual(row["manual_intervention_movements"], 2)


if __name__ == "__main__":
    unittest.main()
