from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.currency import Currency
from app.repositories.account_repository import AccountRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.recommendation import (
    AnalysisWindow,
    CategoryBreakdownItem,
    CurrencyRecommendationGroup,
    ManualInterventionMetrics,
    RecommendationsResponse,
)


ANALYSIS_MONTHS = 6


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.account_repository = AccountRepository(db)
        self.transaction_repository = TransactionRepository(db)

    @staticmethod
    def _currency(value: Currency | str) -> Currency:
        if isinstance(value, Currency):
            return value
        return Currency(value)

    @staticmethod
    def _amount(value: Decimal | int | float | None) -> Decimal:
        if value is None:
            return Decimal("0")
        return value if isinstance(value, Decimal) else Decimal(str(value))

    @classmethod
    def _window_for_latest_date(
        cls,
        latest_date: date | None,
    ) -> tuple[date, date] | None:
        if latest_date is None:
            return None

        latest_month = date(latest_date.year, latest_date.month, 1)
        end_date = latest_month - timedelta(days=1)
        month_index = latest_month.year * 12 + latest_month.month - 1
        first_month_index = month_index - ANALYSIS_MONTHS
        first_year, first_month_index = divmod(first_month_index, 12)
        start_date = date(first_year, first_month_index + 1, 1)
        return start_date, end_date

    @staticmethod
    def _coverage_level(coverage_pct: float) -> str:
        if coverage_pct >= 80:
            return "HIGH"
        if coverage_pct >= 50:
            return "MEDIUM"
        return "LOW"

    async def get_manual_intervention_metrics(
        self,
        user_id: UUID,
    ) -> ManualInterventionMetrics:
        row = await self.transaction_repository.get_manual_intervention_metrics(
            user_id
        )
        imported = int(row["imported_movements"] or 0)
        intervention = int(row["manual_intervention_movements"] or 0)
        percentage = (
            round(intervention / imported * 100, 2)
            if imported
            else 0.0
        )
        return ManualInterventionMetrics(
            imported_movements=imported,
            automatically_classified_movements=int(
                row["automatically_classified_movements"] or 0
            ),
            pending_review_movements=int(
                row["pending_review_movements"] or 0
            ),
            manually_corrected_movements=int(
                row["manually_corrected_movements"] or 0
            ),
            manual_intervention_movements=intervention,
            manual_intervention_pct=percentage,
        )

    async def get_user_analysis(
        self,
        user_id: UUID,
    ) -> RecommendationsResponse:
        manual_intervention_metrics = (
            await self.get_manual_intervention_metrics(user_id)
        )
        accounts = await self.account_repository.get_all_by_user(user_id)
        active_accounts = [
            account
            for account in accounts
            if account.is_active and account.deleted_at is None
        ]

        accounts_by_currency: dict[Currency, list[object]] = defaultdict(list)
        for account in active_accounts:
            accounts_by_currency[self._currency(account.currency)].append(account)

        if not accounts_by_currency:
            return RecommendationsResponse(
                analysis_window=AnalysisWindow(months=ANALYSIS_MONTHS),
                currency_groups=[],
                manual_intervention_metrics=manual_intervention_metrics,
            )

        latest_rows = (
            await self.transaction_repository
            .get_recommendation_latest_month_by_currency(user_id)
        )
        latest_dates = {
            self._currency(row["currency"]): row["latest_date"]
            for row in latest_rows
        }
        windows: dict[Currency, tuple[date, date]] = {}
        windows_by_currency: dict[Currency, tuple[date, date] | None] = {}
        for currency in accounts_by_currency:
            window = self._window_for_latest_date(latest_dates.get(currency))
            windows_by_currency[currency] = window
            if window is not None:
                windows[currency] = window

        aggregate_rows = (
            await self.transaction_repository
            .get_recommendation_aggregates(user_id, windows)
            if windows
            else []
        )
        totals: dict[Currency, dict[str, object]] = {
            currency: {
                "total_movements": 0,
                "categorized_movements": 0,
                "total_income": Decimal("0"),
                "total_expenses": Decimal("0"),
                "categories": {},
            }
            for currency in accounts_by_currency
        }

        for row in aggregate_rows:
            currency = self._currency(row["currency"])
            group = totals[currency]
            group["total_movements"] = (
                int(group["total_movements"]) + int(row["total_movements"])
            )
            group["categorized_movements"] = (
                int(group["categorized_movements"])
                + int(row["categorized_movements"])
            )
            group["total_income"] = (
                self._amount(group["total_income"])
                + self._amount(row["total_income"])
            )
            group["total_expenses"] = (
                self._amount(group["total_expenses"])
                + self._amount(row["total_expenses"])
            )

            category_id = row["category_id"]
            movement_count = int(row["category_movement_count"])
            if category_id is not None and movement_count:
                categories = group["categories"]
                category = categories.setdefault(
                    category_id,
                    {
                        "training_label": row["training_label"],
                        "name": row["name"],
                        "category_type": row["category_type"],
                        "ine_code": row["ine_code"],
                        "ine_name": row["ine_name"],
                        "amount": Decimal("0"),
                        "movement_count": 0,
                    },
                )
                category["amount"] += self._amount(
                    row["categorized_expenses"]
                )
                category["movement_count"] += movement_count

        currency_groups = []
        for currency, accounts_in_currency in accounts_by_currency.items():
            group_totals = totals[currency]
            total_movements = int(group_totals["total_movements"])
            categorized_movements = int(group_totals["categorized_movements"])
            uncategorized_movements = (
                total_movements - categorized_movements
            )
            coverage_pct = (
                categorized_movements / total_movements * 100
                if total_movements
                else 0.0
            )
            total_income = self._amount(group_totals["total_income"])
            total_expenses = self._amount(group_totals["total_expenses"])
            net_cashflow = total_income - total_expenses
            savings_rate_pct = (
                float(net_cashflow / total_income * 100)
                if total_income > 0
                else None
            )
            category_values = list(group_totals["categories"].values())
            categorized_expenses_total = sum(
                (category["amount"] for category in category_values),
                Decimal("0"),
            )
            category_breakdown = [
                CategoryBreakdownItem(
                    training_label=category["training_label"],
                    name=category["name"],
                    category_type=category["category_type"],
                    ine_code=category["ine_code"],
                    ine_name=category["ine_name"],
                    amount=float(category["amount"]),
                    movement_count=category["movement_count"],
                    percentage_of_categorized_expenses=(
                        float(
                            category["amount"]
                            / categorized_expenses_total
                            * 100
                        )
                        if categorized_expenses_total > 0
                        else 0.0
                    ),
                )
                for category in sorted(
                    category_values,
                    key=lambda item: (-item["amount"], item["training_label"] or ""),
                )
            ]
            window = windows_by_currency[currency]
            currency_groups.append(
                CurrencyRecommendationGroup(
                    currency=currency,
                    account_count=len(accounts_in_currency),
                    analysis_window=AnalysisWindow(
                        months=ANALYSIS_MONTHS,
                        from_date=window[0] if window else None,
                        to_date=window[1] if window else None,
                    ),
                    total_movements=total_movements,
                    categorized_movements=categorized_movements,
                    uncategorized_movements=uncategorized_movements,
                    categorization_coverage_pct=round(coverage_pct, 2),
                    coverage_pct=round(coverage_pct, 2),
                    coverage_level=self._coverage_level(coverage_pct),
                    total_income=float(total_income),
                    total_expenses=float(total_expenses),
                    net_cashflow=float(net_cashflow),
                    savings_rate_pct=(
                        round(savings_rate_pct, 2)
                        if savings_rate_pct is not None
                        else None
                    ),
                    category_breakdown=category_breakdown,
                )
            )

        currency_groups.sort(key=lambda group: group.currency.value)
        group_windows = {
            (
                group.analysis_window.from_date,
                group.analysis_window.to_date,
            )
            for group in currency_groups
        }
        common_window = (
            next(iter(group_windows))
            if len(group_windows) == 1
            else (None, None)
        )

        return RecommendationsResponse(
            analysis_window=AnalysisWindow(
                months=ANALYSIS_MONTHS,
                from_date=common_window[0],
                to_date=common_window[1],
            ),
            currency_groups=currency_groups,
            manual_intervention_metrics=manual_intervention_metrics,
        )