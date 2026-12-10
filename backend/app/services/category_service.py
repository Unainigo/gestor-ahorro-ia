from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.category_type import (
    CategoryType,
)
from app.repositories.category_repository import (
    CategoryRepository,
)


class CategoryService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.repository = (
            CategoryRepository(db)
        )

    async def get_categories(self):
        return await self.repository.get_all_active()

    async def get_category_by_type(
        self,
        category_type: CategoryType,
    ):

        return await (
            self.repository.get_by_type(
                category_type
            )
        )

    async def get_category_by_training_label(
        self,
        training_label: str,
    ):
        return await self.repository.get_by_training_label(
            training_label
        )