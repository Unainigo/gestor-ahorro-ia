from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus


class ClassificationCandidate(BaseModel):
    category_label: str
    confidence_score: int = Field(ge=0, le=100)
    classification_source: ClassificationSource
    review_status: ReviewStatus
    model_id: UUID | None = None


class ClassifiedTransaction(BaseModel):
    category_id: UUID
    category_label: str
    confidence_score: int = Field(ge=0, le=100)
    classification_source: ClassificationSource = ClassificationSource.ML_MODEL
    review_status: ReviewStatus
    model_id: UUID | None = None


class CategoryClassificationInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    training_label: str
    ine_code: str | None
    ine_name: str | None


class TransactionClassificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    predicted_category_id: UUID
    predicted_category: CategoryClassificationInfo
    model_id: UUID | None
    classification_source: ClassificationSource
    confidence_score: Decimal | None
    review_status: ReviewStatus
    corrected_by_user_id: UUID | None
    correction_reason: str | None
    previous_classification_id: UUID | None
    created_at: datetime


class ClassificationCorrectionRequest(BaseModel):
    category_id: UUID
    reason: str | None = Field(default=None, max_length=1000)
