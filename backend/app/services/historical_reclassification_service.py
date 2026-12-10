from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums.review_status import ReviewStatus
from app.models.category import Category
from app.models.transaction_classification import TransactionClassification
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_classification_repository import (
    TransactionClassificationRepository,
)
from app.repositories.transaction_repository import TransactionRepository
from app.services.classification_service import ClassificationService
from app.services.import_service import ImportService


MIN_RECLASSIFICATION_CONFIDENCE = 85
DEFAULT_EXCLUDED_LABELS = frozenset({"transfer"})


@dataclass
class ReclassificationStats:
    scanned: int = 0
    classified: int = 0
    invalid_descriptions: int = 0
    below_confidence: int = 0
    pending_review: int = 0
    missing_active_categories: Counter[str] = field(default_factory=Counter)
    excluded_by_label: Counter[str] = field(default_factory=Counter)
    by_training_label: Counter[str] = field(default_factory=Counter)
    by_confidence_score: Counter[str] = field(default_factory=Counter)
    by_review_status: Counter[str] = field(default_factory=Counter)
    by_flow: Counter[str] = field(default_factory=Counter)
    would_reclassify: int = 0
    applied: int = 0

    def merge(self, other: "ReclassificationStats") -> None:
        self.scanned += other.scanned
        self.classified += other.classified
        self.invalid_descriptions += other.invalid_descriptions
        self.below_confidence += other.below_confidence
        self.pending_review += other.pending_review
        self.missing_active_categories.update(
            other.missing_active_categories
        )
        self.excluded_by_label.update(other.excluded_by_label)
        self.by_training_label.update(other.by_training_label)
        self.by_confidence_score.update(other.by_confidence_score)
        self.by_review_status.update(other.by_review_status)
        self.by_flow.update(other.by_flow)
        self.would_reclassify += other.would_reclassify
        self.applied += other.applied

    def as_dict(self, *, dry_run: bool) -> dict[str, object]:
        return {
            "mode": "dry-run" if dry_run else "apply",
            "scanned": self.scanned,
            "classified": self.classified,
            "invalid_descriptions": self.invalid_descriptions,
            "below_confidence": self.below_confidence,
            "pending_review": self.pending_review,
            "missing_active_categories": dict(
                sorted(self.missing_active_categories.items())
            ),
            "excluded_by_label": dict(
                sorted(self.excluded_by_label.items())
            ),
            "would_reclassify": self.would_reclassify,
            "applied": self.applied,
            "by_training_label": dict(
                sorted(self.by_training_label.items())
            ),
            "by_confidence_score": dict(
                sorted(self.by_confidence_score.items())
            ),
            "by_review_status": dict(
                sorted(self.by_review_status.items())
            ),
            "by_flow": dict(sorted(self.by_flow.items())),
        }


class HistoricalReclassificationService:
    def __init__(
        self,
        db: AsyncSession,
        *,
        import_service: ImportService | None = None,
    ):
        self.db = db
        self.transaction_repository = TransactionRepository(db)
        self.category_repository = CategoryRepository(db)
        self.classification_repository = (
            TransactionClassificationRepository(db)
        )
        self.import_service = import_service or ImportService()

    async def run(
        self,
        *,
        dry_run: bool = True,
        batch_size: int = 500,
        max_transactions: int | None = None,
        exclude_labels: set[str] | None = None,
    ) -> ReclassificationStats:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")
        if max_transactions is not None and max_transactions <= 0:
            raise ValueError("max_transactions must be greater than zero")

        excluded = {
            label.strip().casefold()
            for label in DEFAULT_EXCLUDED_LABELS
        }
        if exclude_labels:
            excluded.update(
                label.strip().casefold()
                for label in exclude_labels
            )

        stats = ReclassificationStats()
        cursor: tuple[datetime, UUID] | None = None

        while (
            max_transactions is None
            or stats.scanned < max_transactions
        ):
            remaining = (
                batch_size
                if max_transactions is None
                else min(batch_size, max_transactions - stats.scanned)
            )
            batch_stats = ReclassificationStats()

            async with self.db.begin():
                transactions = (
                    await self.transaction_repository
                    .get_uncategorized_without_classifications(
                        limit=remaining,
                        cursor=cursor,
                        for_update=not dry_run,
                    )
                )
                if not transactions:
                    break

                batch_stats.scanned = len(transactions)
                last_transaction = transactions[-1]
                cursor = (
                    last_transaction.created_at,
                    last_transaction.id,
                )

                prepared = []
                for transaction in transactions:
                    description = transaction.description
                    if not description or not description.strip():
                        batch_stats.invalid_descriptions += 1
                        continue

                    normalized = self.import_service.prepare_description(
                        description
                    )
                    if not normalized or not normalized.strip():
                        batch_stats.invalid_descriptions += 1
                        continue

                    prepared.append(
                        (transaction, description, normalized)
                    )

                if prepared:
                    classifications = (
                        ClassificationService.classify_descriptions(
                            [normalized for _, _, normalized in prepared],
                            rule_descriptions=[
                                description
                                for _, description, _ in prepared
                            ],
                        )
                    )
                    if len(classifications) != len(prepared):
                        raise RuntimeError(
                            "Classifier returned an unexpected number "
                            "of classifications."
                        )
                    batch_stats.classified = len(classifications)

                    categories: dict[str, Category | None] = {}
                    for (
                        (transaction, _, normalized),
                        classification,
                    ) in zip(prepared, classifications, strict=True):
                        if (
                            classification.confidence_score
                            < MIN_RECLASSIFICATION_CONFIDENCE
                        ):
                            batch_stats.below_confidence += 1
                        if (
                            classification.review_status
                            != ReviewStatus.NOT_REQUIRED
                        ):
                            batch_stats.pending_review += 1
                        if (
                            classification.confidence_score
                            < MIN_RECLASSIFICATION_CONFIDENCE
                            or classification.review_status
                            != ReviewStatus.NOT_REQUIRED
                        ):
                            continue

                        label = classification.category_label
                        if label.casefold() in excluded:
                            batch_stats.excluded_by_label[label] += 1
                            continue

                        if label not in categories:
                            categories[label] = (
                                await self.category_repository
                                .get_by_training_label(label)
                            )
                        category = categories[label]
                        if category is None:
                            batch_stats.missing_active_categories[
                                label
                            ] += 1
                            if not dry_run:
                                raise ValueError(
                                    "No active category configured for "
                                    f"classification label {label!r}."
                                )
                            continue

                        batch_stats.would_reclassify += 1
                        batch_stats.by_training_label[label] += 1
                        batch_stats.by_confidence_score[
                            str(classification.confidence_score)
                        ] += 1
                        batch_stats.by_review_status[
                            classification.review_status.value
                        ] += 1
                        batch_stats.by_flow[
                            "income" if transaction.is_income else "expense"
                        ] += 1

                        if dry_run:
                            continue

                        transaction.category_id = category.id
                        transaction.normalized_description = normalized
                        event = TransactionClassification(
                            transaction_id=transaction.id,
                            predicted_category_id=category.id,
                            model_id=classification.model_id,
                            classification_source=(
                                classification.classification_source
                            ),
                            confidence_score=Decimal(
                                classification.confidence_score
                            ),
                            review_status=classification.review_status,
                        )
                        self.classification_repository.add(event)
                        batch_stats.applied += 1

                    if not dry_run and batch_stats.applied:
                        await self.db.flush()

            stats.merge(batch_stats)

        return stats
