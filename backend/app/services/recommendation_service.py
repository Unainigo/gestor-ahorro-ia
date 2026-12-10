from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.category_type import CategoryType
from app.core.enums.recommendation_priority import RecommendationPriority
from app.schemas.recommendation import (
    CurrencyRecommendationGroup,
    FinancialRecommendation,
    RecommendationsResponse,
)
from app.services.analytics_service import AnalyticsService


# Tunable MVP thresholds; these are not external or population benchmarks.
LOW_SAVINGS_RATE_THRESHOLD_PCT = 5.0
CATEGORY_CONCENTRATION_THRESHOLD_PCT = 40.0
DISCRETIONARY_SPENDING_THRESHOLD_PCT = 20.0
DISCRETIONARY_TRAINING_LABELS = frozenset(
    {"restaurant", "leisure", "streaming", "subscriptions"}
)
EXCLUDED_CONCENTRATION_LABELS = frozenset({"transfer", "other"})


class RecommendationService:
    def __init__(self, db: AsyncSession):
        self.analytics_service = AnalyticsService(db)

    @staticmethod
    def _enum_value(value: object) -> str | None:
        if value is None:
            return None
        return str(getattr(value, "value", value)).casefold()

    @staticmethod
    def _amount(value: float) -> Decimal:
        return Decimal(str(value))

    def _recommendations_for_group(
        self,
        group: CurrencyRecommendationGroup,
    ) -> list[FinancialRecommendation]:
        recommendations: list[FinancialRecommendation] = []
        total_income = self._amount(group.total_income)
        total_expenses = self._amount(group.total_expenses)
        net_cashflow = self._amount(group.net_cashflow)

        if net_cashflow < 0:
            evidence = {
                "total_income": group.total_income,
                "total_expenses": group.total_expenses,
                "net_cashflow": group.net_cashflow,
            }
            if group.savings_rate_pct is not None:
                evidence["savings_rate_pct"] = group.savings_rate_pct
            recommendations.append(
                FinancialRecommendation(
                    code="SAVINGS_RATE",
                    priority=RecommendationPriority.HIGH,
                    title="Revisa tu flujo de caja",
                    message=(
                        "En el periodo analizado, tus gastos superaron tus "
                        "ingresos. Puede ser útil revisar los movimientos "
                        "que más contribuyen a este resultado."
                    ),
                    coverage_level=group.coverage_level,
                    evidence=evidence,
                )
            )
        elif (
            total_income > 0
            and group.savings_rate_pct is not None
            and group.savings_rate_pct
            < LOW_SAVINGS_RATE_THRESHOLD_PCT
        ):
            recommendations.append(
                FinancialRecommendation(
                    code="SAVINGS_RATE",
                    priority=RecommendationPriority.MEDIUM,
                    title="Revisa tu tasa de ahorro",
                    message=(
                        "Tu tasa de ahorro en el periodo analizado está por "
                        "debajo del umbral interno orientativo del 5 %. "
                        "Puedes revisar tus ingresos y gastos para valorar "
                        "si hay margen de ajuste."
                    ),
                    coverage_level=group.coverage_level,
                    evidence={
                        "total_income": group.total_income,
                        "total_expenses": group.total_expenses,
                        "net_cashflow": group.net_cashflow,
                        "savings_rate_pct": group.savings_rate_pct,
                    },
                )
            )

        for category in group.category_breakdown:
            label = (category.training_label or "").casefold()
            category_type = self._enum_value(category.category_type)
            percentage = category.percentage_of_categorized_expenses
            evidence = {
                "category_expense_amount": category.amount,
                "categorized_expenses_total": sum(
                    item.amount for item in group.category_breakdown
                ),
                "percentage_of_categorized_expenses": percentage,
                "movement_count": float(category.movement_count),
            }
            category_reference = (
                category.name or category.training_label or "esta categoría"
            )
            if (
                label not in EXCLUDED_CONCENTRATION_LABELS
                and category_type != CategoryType.INCOME.value
                and percentage >= CATEGORY_CONCENTRATION_THRESHOLD_PCT
            ):
                recommendations.append(
                    FinancialRecommendation(
                        code="CATEGORY_CONCENTRATION",
                        priority=RecommendationPriority.MEDIUM,
                        title="Gasto concentrado en una categoría",
                        message=(
                            f"{category_reference} representa el "
                            f"{percentage:.1f} % de tu gasto categorizado en "
                            "el periodo analizado. Puede ser útil revisar "
                            "esta parte de tus propios gastos."
                        ),
                        category_training_label=category.training_label,
                        ine_code=category.ine_code,
                        ine_name=category.ine_name,
                        coverage_level=group.coverage_level,
                        evidence=evidence,
                    )
                )

            if (
                label in DISCRETIONARY_TRAINING_LABELS
                and percentage >= DISCRETIONARY_SPENDING_THRESHOLD_PCT
            ):
                recommendations.append(
                    FinancialRecommendation(
                        code="DISCRETIONARY_SPENDING",
                        priority=RecommendationPriority.MEDIUM,
                        title="Área potencial de revisión",
                        message=(
                            f"{category_reference} representa el "
                            f"{percentage:.1f} % de tu gasto categorizado. "
                            "Puede ser un área potencial de revisión; esto "
                            "no implica que el gasto sea incorrecto."
                        ),
                        category_training_label=category.training_label,
                        ine_code=category.ine_code,
                        ine_name=category.ine_name,
                        coverage_level=group.coverage_level,
                        evidence=evidence,
                    )
                )

        return recommendations

    async def get_recommendations(
        self,
        user_id: UUID,
    ) -> RecommendationsResponse:
        analysis = await self.analytics_service.get_user_analysis(user_id)
        for group in analysis.currency_groups:
            group.recommendations = self._recommendations_for_group(group)
        return analysis