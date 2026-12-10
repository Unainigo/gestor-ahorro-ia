from uuid import UUID

from pydantic import BaseModel
from pydantic import ConfigDict

from app.core.enums.category_type import CategoryType


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    training_label: str
    category_type: CategoryType
    description: str | None
    ine_code: str | None
    ine_name: str | None
    is_active: bool
