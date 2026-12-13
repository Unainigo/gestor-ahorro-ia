from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums.category_type import CategoryType
from app.core.enums.currency import Currency
from app.core.enums.recommendation_priority import RecommendationPriority


CoverageLevel = Literal["HIGH", "MEDIUM", "LOW"]


class AnalysisWindow(BaseModel):
    months: int = Field(default=6, ge=1)
    from_date: date | None = Field(default=None, alias="from")
    to_date: date | None = Field(default=None, alias="to")

    model_config = ConfigDict(populate_by_name=True)


class CategoryBreakdownItem(BaseModel):
    training_label: str | None = None
    name: str | None = None
    category_type: CategoryType | None = None
    ine_code: str | None = None
    ine_name: str | None = None
    amount: float
    movement_count: int
    percentage_of_categorized_expenses: float


class FinancialRecommendation(BaseModel):
    code: Literal[
        "SAVINGS_RATE",
        "CATEGORY_CONCENTRATION",
        "DISCRETIONARY_SPENDING",
    ]
    priority: RecommendationPriority
    title: str
    message: str
    category_training_label: str | None = None
    ine_code: str | None = None
    ine_name: str | None = None
    coverage_level: CoverageLevel
    evidence: dict[str, float]


class CurrencyRecommendationGroup(BaseModel):
    currency: Currency
    account_count: int
    analysis_window: AnalysisWindow
    total_movements: int
    categorized_movements: int
    uncategorized_movements: int
    categorization_coverage_pct: float
    coverage_pct: float
    coverage_level: CoverageLevel
    total_income: float
    total_expenses: float
    net_cashflow: float
    savings_rate_pct: float | None = None
    category_breakdown: list[CategoryBreakdownItem] = Field(
        default_factory=list
    )
    recommendations: list[FinancialRecommendation] = Field(
        default_factory=list
    )


class ManualInterventionMetrics(BaseModel):
    imported_movements: int
    automatically_classified_movements: int
    pending_review_movements: int
    manually_corrected_movements: int
    manual_intervention_movements: int
    manual_intervention_pct: float


class RecommendationsResponse(BaseModel):
    analysis_window: AnalysisWindow
    currency_groups: list[CurrencyRecommendationGroup] = Field(
        default_factory=list
    )
    manual_intervention_metrics: ManualInterventionMetrics = Field(
        default_factory=lambda: ManualInterventionMetrics(
            imported_movements=0,
            automatically_classified_movements=0,
            pending_review_movements=0,
            manually_corrected_movements=0,
            manual_intervention_movements=0,
            manual_intervention_pct=0,
        )
    )