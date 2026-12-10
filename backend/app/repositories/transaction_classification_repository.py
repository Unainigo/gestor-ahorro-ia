from uuid import UUID

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.review_status import ReviewStatus
from app.models.transaction_classification import TransactionClassification


class TransactionClassificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def add(self, classification: TransactionClassification) -> None:
        self.db.add(classification)

    async def get_latest_for_transaction(
        self,
        transaction_id: UUID,
    ) -> TransactionClassification | None:
        query = (
            select(TransactionClassification)
            .where(
                TransactionClassification.transaction_id
                == transaction_id
            )
            .order_by(
                TransactionClassification.created_at.desc(),
                TransactionClassification.id.desc(),
            )
            .limit(1)
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_for_transaction(
        self,
        transaction_id: UUID,
    ) -> list[TransactionClassification]:
        query = (
            select(TransactionClassification)
            .where(
                TransactionClassification.transaction_id
                == transaction_id
            )
            .order_by(
                TransactionClassification.created_at,
                TransactionClassification.id,
            )
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_pending_reviews(
        self,
    ) -> list[TransactionClassification]:
        ranked_events = (
            select(
                TransactionClassification.id.label("id"),
                func.row_number()
                .over(
                    partition_by=TransactionClassification.transaction_id,
                    order_by=(
                        TransactionClassification.created_at.desc(),
                        TransactionClassification.id.desc(),
                    ),
                )
                .label("event_rank"),
            )
            .subquery()
        )
        query = (
            select(TransactionClassification)
            .join(
                ranked_events,
                TransactionClassification.id == ranked_events.c.id,
            )
            .where(
                ranked_events.c.event_rank == 1,
                TransactionClassification.review_status
                == ReviewStatus.PENDING_REVIEW,
            )
            .order_by(TransactionClassification.created_at)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
