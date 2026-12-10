from collections.abc import AsyncIterator
from uuid import UUID

from sqlalchemy import and_
from sqlalchemy import case
from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.transaction_classification import TransactionClassification


class TrainingDatasetRepository:
    MIN_AUTOMATIC_CONFIDENCE = 80
    FETCH_BATCH_SIZE = 500

    def __init__(self, db: AsyncSession):
        self.db = db

    async def stream_rows(
        self,
        user_id: UUID,
    ) -> AsyncIterator[dict]:
        ranked_events = (
            select(
                TransactionClassification.id.label("classification_id"),
                TransactionClassification.transaction_id.label(
                    "transaction_id"
                ),
                TransactionClassification.predicted_category_id.label(
                    "predicted_category_id"
                ),
                TransactionClassification.classification_source.label(
                    "classification_source"
                ),
                TransactionClassification.confidence_score.label(
                    "confidence_score"
                ),
                TransactionClassification.review_status.label(
                    "review_status"
                ),
                TransactionClassification.created_at.label("created_at"),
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
            .subquery("ranked_classifications")
        )

        user_correction = (
            ranked_events.c.classification_source
            == ClassificationSource.USER_CORRECTION
        )
        automatic_classification = and_(
            ranked_events.c.classification_source.in_(
                (
                    ClassificationSource.RULE_ENGINE,
                    ClassificationSource.ML_MODEL,
                )
            ),
            ranked_events.c.confidence_score
            >= self.MIN_AUTOMATIC_CONFIDENCE,
        )

        eligible_rows = (
            select(
                Transaction.normalized_description.label(
                    "normalized_description"
                ),
                Category.id.label("category_id"),
                Category.training_label.label("training_label"),
                ranked_events.c.classification_source,
                ranked_events.c.confidence_score,
                ranked_events.c.classification_id,
                ranked_events.c.created_at,
            )
            .select_from(Transaction)
            .join(Account, Account.id == Transaction.account_id)
            .join(
                ranked_events,
                ranked_events.c.transaction_id == Transaction.id,
            )
            .join(Category, Category.id == Transaction.category_id)
            .where(
                Account.user_id == user_id,
                Account.deleted_at.is_(None),
                Transaction.deleted_at.is_(None),
                Transaction.category_id.is_not(None),
                ranked_events.c.event_rank == 1,
                ranked_events.c.predicted_category_id
                == Transaction.category_id,
                ranked_events.c.review_status != ReviewStatus.PENDING_REVIEW,
                or_(user_correction, automatic_classification),
                Transaction.normalized_description.is_not(None),
                func.length(func.trim(Transaction.normalized_description)) > 0,
                Category.is_active.is_(True),
                Category.deleted_at.is_(None),
                func.length(func.trim(Category.training_label)) > 0,
            )
        )

        eligible = eligible_rows.cte("eligible_rows")
        normalized_key = func.lower(
            func.trim(eligible.c.normalized_description)
        )
        conflicting_descriptions = (
            select(normalized_key.label("normalized_key"))
            .group_by(normalized_key)
            .having(
                func.count(func.distinct(eligible.c.training_label)) > 1
            )
            .cte("conflicting_descriptions")
        )
        conflict_free = (
            select(eligible)
            .select_from(
                eligible.outerjoin(
                    conflicting_descriptions,
                    normalized_key
                    == conflicting_descriptions.c.normalized_key,
                )
            )
            .where(conflicting_descriptions.c.normalized_key.is_(None))
            .cte("conflict_free_rows")
        )

        dedupe_key = (
            func.lower(func.trim(conflict_free.c.normalized_description)),
            conflict_free.c.training_label,
        )
        correction_priority = case(
            (
                conflict_free.c.classification_source
                == ClassificationSource.USER_CORRECTION,
                1,
            ),
            else_=0,
        )
        ranked_examples = (
            select(
                conflict_free.c.normalized_description,
                conflict_free.c.category_id,
                conflict_free.c.training_label,
                conflict_free.c.classification_source,
                conflict_free.c.confidence_score,
                func.count()
                .over(partition_by=dedupe_key)
                .label("occurrence_count"),
                func.row_number()
                .over(
                    partition_by=dedupe_key,
                    order_by=(
                        correction_priority.desc(),
                        conflict_free.c.confidence_score.desc().nulls_last(),
                        conflict_free.c.created_at.desc(),
                        conflict_free.c.classification_id.desc(),
                    ),
                )
                .label("duplicate_rank"),
            )
            .cte("ranked_examples")
        )
        statement = (
            select(
                ranked_examples.c.normalized_description,
                ranked_examples.c.category_id,
                ranked_examples.c.training_label,
                ranked_examples.c.classification_source,
                ranked_examples.c.confidence_score,
                ranked_examples.c.occurrence_count,
            )
            .where(ranked_examples.c.duplicate_rank == 1)
            .order_by(
                ranked_examples.c.normalized_description,
                ranked_examples.c.training_label,
            )
            .execution_options(yield_per=self.FETCH_BATCH_SIZE)
        )

        result = await self.db.stream(statement)
        try:
            async for row in result.mappings():
                yield dict(row)
        finally:
            await result.close()
