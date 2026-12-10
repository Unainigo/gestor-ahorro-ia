from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.core.enums.category_type import (
    CategoryType,
)


class CategoryRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def get_all_active(self) -> list[Category]:
        query = (
            select(Category)
            .where(
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
            )
            .order_by(Category.name)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_type(
        self,
        category_type: CategoryType,
    ) -> list[Category]:

        query = (
            select(Category)
            .where(
                Category.category_type == category_type,
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
            )
            .order_by(Category.name)
        )

        result = await self.db.execute(
            query
        )

        return list(result.scalars().all())

    async def get_by_training_label(
        self,
        training_label: str,
    ) -> Category | None:
        query = (
            select(Category)
            .where(
                Category.training_label == training_label,
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_active_by_training_labels(
        self,
        training_labels: set[str],
        *,
        for_update: bool = False,
    ) -> list[Category]:
        if not training_labels:
            return []

        query = (
            select(Category)
            .where(
                Category.training_label.in_(training_labels),
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
            )
        )
        if for_update:
            query = query.with_for_update()

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_id(
        self,
        category_id: UUID,
    ) -> Category | None:
        query = (
            select(Category)
            .where(
                Category.id == category_id,
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()