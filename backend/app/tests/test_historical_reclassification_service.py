import unittest
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.models.transaction_classification import TransactionClassification
from app.schemas.classification import ClassificationCandidate
from app.services.historical_reclassification_service import (
    HistoricalReclassificationService,
)


class _TransactionRepository:
    def __init__(self, transactions):
        self.transactions = transactions
        self.requests = []

    async def get_uncategorized_without_classifications(
        self,
        *,
        limit,
        cursor=None,
        for_update=False,
    ):
        self.requests.append((limit, for_update))
        eligible = [
            transaction
            for transaction in self.transactions
            if transaction.deleted_at is None
            and transaction.category_id is None
            and not transaction.is_user_verified
            and transaction.description.strip()
            and not transaction.classifications
            and (
                cursor is None
                or (transaction.created_at, transaction.id) > cursor
            )
        ]
        eligible.sort(key=lambda transaction: (transaction.created_at, transaction.id))
        return eligible[:limit]


class _ClassificationRepository:
    def __init__(self, transactions):
        self.transactions = transactions
        self.events = []

    def add(self, event):
        transaction = next(
            item
            for item in self.transactions
            if item.id == event.transaction_id
        )
        transaction.classifications.append(event)
        self.events.append(event)


class _Transaction:
    def __init__(self, description, *, is_income=False):
        self.id = uuid4()
        self.created_at = datetime.now(timezone.utc)
        self.deleted_at = None
        self.category_id = None
        self.is_user_verified = False
        self.description = description
        self.normalized_description = None
        self.is_income = is_income
        self.classifications = []


class _TransactionContext:
    def __init__(self, db):
        self.db = db

    async def __aenter__(self):
        return self

    async def __aexit__(self, error_type, error, traceback):
        if error_type is None:
            self.db.commits += 1
        else:
            self.db.rollbacks += 1
        return False


class _Session:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.flush = AsyncMock()

    def begin(self):
        return _TransactionContext(self)


class HistoricalReclassificationServiceTests(
    unittest.IsolatedAsyncioTestCase
):
    def _create_service(self, transactions, categories):
        db = _Session()
        transaction_repository = _TransactionRepository(transactions)
        classification_repository = _ClassificationRepository(transactions)
        category_repository = Mock()
        category_repository.get_by_training_label = AsyncMock(
            side_effect=lambda label: categories.get(label)
        )

        with (
            patch(
                "app.services.historical_reclassification_service."
                "TransactionRepository",
                return_value=transaction_repository,
            ),
            patch(
                "app.services.historical_reclassification_service."
                "CategoryRepository",
                return_value=category_repository,
            ),
            patch(
                "app.services.historical_reclassification_service."
                "TransactionClassificationRepository",
                return_value=classification_repository,
            ),
        ):
            service = HistoricalReclassificationService(db)

        return (
            service,
            db,
            transaction_repository,
            classification_repository,
        )

    @staticmethod
    def _candidate(label, confidence, review_status):
        return ClassificationCandidate(
            category_label=label,
            confidence_score=confidence,
            classification_source=ClassificationSource.RULE_ENGINE,
            review_status=review_status,
        )

    @patch(
        "app.services.historical_reclassification_service."
        "ClassificationService.classify_descriptions"
    )
    async def test_dry_run_counts_candidates_without_mutating_rows(
        self,
        classify_descriptions,
    ):
        transactions = [
            _Transaction("TJ-MERCADONA BARAÑAIN"),
            _Transaction("TRF. PERIODICA"),
            _Transaction("UNKNOWN"),
        ]
        classify_descriptions.return_value = [
            self._candidate("supermarket", 95, ReviewStatus.NOT_REQUIRED),
            self._candidate("transfer", 85, ReviewStatus.NOT_REQUIRED),
            self._candidate("leisure", 70, ReviewStatus.PENDING_REVIEW),
        ]
        service, db, _, classification_repository = self._create_service(
            transactions,
            {"supermarket": SimpleNamespace(id=uuid4())},
        )

        stats = await service.run(dry_run=True, batch_size=10)

        self.assertEqual(stats.scanned, 3)
        self.assertEqual(stats.classified, 3)
        self.assertEqual(stats.would_reclassify, 1)
        self.assertEqual(stats.excluded_by_label["transfer"], 1)
        self.assertEqual(stats.below_confidence, 1)
        self.assertEqual(stats.pending_review, 1)
        self.assertEqual(stats.by_training_label["supermarket"], 1)
        self.assertEqual(stats.by_confidence_score["95"], 1)
        self.assertEqual(stats.by_review_status["NOT_REQUIRED"], 1)
        self.assertEqual(stats.by_flow["expense"], 1)
        self.assertEqual(db.flush.await_count, 0)
        self.assertEqual(classification_repository.events, [])
        self.assertTrue(
            all(transaction.category_id is None for transaction in transactions)
        )
        self.assertTrue(
            all(
                transaction.normalized_description is None
                for transaction in transactions
            )
        )

    @patch(
        "app.services.historical_reclassification_service."
        "ClassificationService.classify_descriptions"
    )
    async def test_apply_persists_category_and_event_atomically_and_is_idempotent(
        self,
        classify_descriptions,
    ):
        transaction = _Transaction("TJ-MERCADONA BARAÑAIN")
        category = SimpleNamespace(id=uuid4())
        classify_descriptions.return_value = [
            self._candidate("supermarket", 85, ReviewStatus.NOT_REQUIRED)
        ]
        service, db, _, classification_repository = self._create_service(
            [transaction],
            {"supermarket": category},
        )

        stats = await service.run(dry_run=False, batch_size=10)

        self.assertEqual(stats.would_reclassify, 1)
        self.assertEqual(stats.applied, 1)
        self.assertEqual(transaction.category_id, category.id)
        self.assertEqual(transaction.description, "TJ-MERCADONA BARAÑAIN")
        self.assertEqual(
            transaction.normalized_description,
            "MERCADONA",
        )
        self.assertEqual(len(classification_repository.events), 1)
        event = classification_repository.events[0]
        self.assertEqual(event.predicted_category_id, category.id)
        self.assertEqual(event.classification_source, ClassificationSource.RULE_ENGINE)
        self.assertEqual(event.review_status, ReviewStatus.NOT_REQUIRED)
        self.assertEqual(event.confidence_score, Decimal(85))
        self.assertEqual(db.flush.await_count, 1)

        second_stats = await service.run(dry_run=False, batch_size=10)

        self.assertEqual(second_stats.scanned, 0)
        self.assertEqual(second_stats.applied, 0)
        self.assertEqual(len(classification_repository.events), 1)

    @patch(
        "app.services.historical_reclassification_service."
        "ClassificationService.classify_descriptions"
    )
    async def test_max_transactions_limits_rows_scanned(
        self,
        classify_descriptions,
    ):
        transactions = [
            _Transaction(f"UNKNOWN {index}")
            for index in range(5)
        ]
        classify_descriptions.side_effect = lambda descriptions, **kwargs: [
            self._candidate("other", 0, ReviewStatus.PENDING_REVIEW)
            for _ in descriptions
        ]
        service, _, transaction_repository, _ = self._create_service(
            transactions,
            {},
        )

        stats = await service.run(
            dry_run=True,
            batch_size=2,
            max_transactions=3,
        )

        self.assertEqual(stats.scanned, 3)
        self.assertEqual(stats.classified, 3)
        self.assertEqual(
            [limit for limit, _ in transaction_repository.requests],
            [2, 1],
        )

    async def test_rejects_non_positive_batch_limits(self):
        service, _, _, _ = self._create_service([], {})

        with self.assertRaises(ValueError):
            await service.run(batch_size=0)

        with self.assertRaises(ValueError):
            await service.run(max_transactions=0)

    @patch(
        "app.services.historical_reclassification_service."
        "ClassificationService.classify_descriptions"
    )
    async def test_apply_rolls_back_if_category_is_not_active(
        self,
        classify_descriptions,
    ):
        transaction = _Transaction("KNOWN DESCRIPTION")
        classify_descriptions.return_value = [
            self._candidate("missing", 95, ReviewStatus.NOT_REQUIRED)
        ]
        service, db, _, classification_repository = self._create_service(
            [transaction],
            {},
        )

        with self.assertRaisesRegex(ValueError, "No active category"):
            await service.run(dry_run=False)

        self.assertEqual(db.rollbacks, 1)
        self.assertIsNone(transaction.category_id)
        self.assertEqual(classification_repository.events, [])


if __name__ == "__main__":
    unittest.main()
