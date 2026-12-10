import unittest

from app.core.enums.category_type import CategoryType
from app.core.enums.currency import Currency
from app.core.enums.recommendation_priority import RecommendationPriority
from app.schemas.recommendation import (
    AnalysisWindow,
    CategoryBreakdownItem,
    CurrencyRecommendationGroup,
)
from app.services.recommendation_service import RecommendationService


class RecommendationServiceTests(unittest.TestCase):
    def _service(self):
        return RecommendationService(object())

    @staticmethod
    def _group(
        *,
        total_income=1000,
        total_expenses=800,
        net_cashflow=200,
        savings_rate_pct=20,
        coverage_level="HIGH",
        categories=None,
    ):
        return CurrencyRecommendationGroup(
            currency=Currency.EUR,
            account_count=1,
            analysis_window=AnalysisWindow(
                months=6,
                from_date="2026-01-01",
                to_date="2026-06-30",
            ),
            total_movements=100,
            categorized_movements=90,
            uncategorized_movements=10,
            categorization_coverage_pct=90,
            coverage_pct=90,
            coverage_level=coverage_level,
            total_income=total_income,
            total_expenses=total_expenses,
            net_cashflow=net_cashflow,
            savings_rate_pct=savings_rate_pct,
            category_breakdown=categories or [],
        )

    @staticmethod
    def _category(
        label,
        percentage,
        *,
        category_type=CategoryType.LEISURE,
        amount=100,
    ):
        return CategoryBreakdownItem(
            training_label=label,
            name=label.title(),
            category_type=category_type,
            ine_code=None,
            ine_name=None,
            amount=amount,
            movement_count=3,
            percentage_of_categorized_expenses=percentage,
        )

    def test_negative_cashflow_recommends_review_and_includes_coverage(self):
        group = self._group(
            total_income=1000,
            total_expenses=1200,
            net_cashflow=-200,
            savings_rate_pct=-20,
            coverage_level="LOW",
        )

        recommendations = self._service()._recommendations_for_group(group)

        self.assertEqual(len(recommendations), 1)
        self.assertEqual(recommendations[0].code, "SAVINGS_RATE")
        self.assertEqual(
            recommendations[0].priority,
            RecommendationPriority.HIGH,
        )
        self.assertEqual(recommendations[0].coverage_level, "LOW")
        self.assertEqual(recommendations[0].evidence["net_cashflow"], -200)

    def test_low_savings_rate_uses_internal_threshold(self):
        service = self._service()

        low = service._recommendations_for_group(
            self._group(
                total_income=1000,
                total_expenses=970,
                net_cashflow=30,
                savings_rate_pct=3,
            )
        )
        at_threshold = service._recommendations_for_group(
            self._group(
                total_income=1000,
                total_expenses=950,
                net_cashflow=50,
                savings_rate_pct=5,
            )
        )

        self.assertEqual([item.code for item in low], ["SAVINGS_RATE"])
        self.assertEqual(low[0].priority, RecommendationPriority.MEDIUM)
        self.assertEqual(at_threshold, [])

    def test_concentration_excludes_transfer_other_and_income_categories(self):
        group = self._group(
            categories=[
                self._category("food", 45, category_type=CategoryType.FOOD),
                self._category("transfer", 70),
                self._category("other", 60, category_type=CategoryType.OTHER),
                self._category("salary", 90, category_type=CategoryType.INCOME),
            ]
        )

        recommendations = self._service()._recommendations_for_group(group)
        concentration = [
            item
            for item in recommendations
            if item.code == "CATEGORY_CONCENTRATION"
        ]

        self.assertEqual(len(concentration), 1)
        self.assertEqual(concentration[0].category_training_label, "food")
        self.assertEqual(
            concentration[0].evidence[
                "percentage_of_categorized_expenses"
            ],
            45,
        )
        self.assertIn("tu gasto categorizado", concentration[0].message)

    def test_discretionary_spending_is_a_review_area_not_a_judgment(self):
        group = self._group(
            categories=[
                self._category(
                    "restaurant",
                    20,
                    category_type=CategoryType.FOOD,
                )
            ]
        )

        recommendations = self._service()._recommendations_for_group(group)

        self.assertEqual(len(recommendations), 1)
        self.assertEqual(
            recommendations[0].code,
            "DISCRETIONARY_SPENDING",
        )
        self.assertEqual(
            recommendations[0].category_training_label,
            "restaurant",
        )
        self.assertIn("área potencial de revisión", recommendations[0].message)
        self.assertIn(
            "no implica que el gasto sea incorrecto",
            recommendations[0].message,
        )

    def test_no_recommendations_when_rule_thresholds_are_not_met(self):
        group = self._group(
            total_income=1000,
            total_expenses=800,
            net_cashflow=200,
            savings_rate_pct=20,
            categories=[
                self._category("food", 39, category_type=CategoryType.FOOD),
                self._category("leisure", 19),
                self._category("transfer", 100),
            ],
        )

        self.assertEqual(
            self._service()._recommendations_for_group(group),
            [],
        )


if __name__ == "__main__":
    unittest.main()
