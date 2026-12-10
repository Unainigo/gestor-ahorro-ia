from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel
from pydantic import Field

from app.core.enums.classification_source import ClassificationSource


class TrainingDatasetRow(BaseModel):
    normalized_description: str
    category_id: UUID
    training_label: str
    classification_source: ClassificationSource
    confidence_score: Decimal | None
    occurrence_count: int = Field(ge=1)
