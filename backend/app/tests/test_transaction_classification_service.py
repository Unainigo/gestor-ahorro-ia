import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from unittest.mock import patch
from uuid import uuid4

from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus
from app.schemas.classification import ClassificationCandidate
from app.services.classification_service import ClassificationService
from app.services.import_service import ImportService
from app.services.transaction_classification_service import (
    TransactionClassificationService,
)
from app.services.transaction_service import TransactionService


class TransactionClassificationServiceTests(unittest.TestCase):
    def test_exact_merchant_match_has_high_confidence(self):
        result = TransactionClassificationService.classify_description(
            "MERCADONA"
        )

        self.assertEqual(result.category_label, "supermarket")
        self.assertEqual(result.confidence_score, 95)
        self.assertEqual(
            result.classification_source,
            ClassificationSource.RULE_ENGINE,
        )
        self.assertEqual(result.review_status, ReviewStatus.NOT_REQUIRED)

    def test_extended_merchant_match_has_strong_confidence(self):
        result = TransactionClassificationService.classify_description(
            "Compra en Mercadona Online"
        )

        self.assertEqual(result.category_label, "supermarket")
        self.assertEqual(result.confidence_score, 85)
        self.assertEqual(result.review_status, ReviewStatus.NOT_REQUIRED)

    def test_partial_and_unknown_matches_require_review(self):
        partial = TransactionClassificationService.classify_description(
            "SUPERMERCADO XYZ"
        )
        unknown = TransactionClassificationService.classify_description(
            "CONCEPTO SIN REGLA"
        )

        self.assertEqual(partial.confidence_score, 70)
        self.assertEqual(partial.review_status, ReviewStatus.PENDING_REVIEW)
        self.assertEqual(unknown.category_label, "other")
        self.assertEqual(unknown.confidence_score, 0)
        self.assertEqual(unknown.review_status, ReviewStatus.PENDING_REVIEW)

    def test_required_merchant_examples_are_classified(self):
        examples = {
            "LIDL": "supermarket",
            "REPSOL": "gas_station",
            "CEPSA": "gas_station",
            "NETFLIX": "streaming",
            "SPOTIFY": "streaming",
            "MOVISTAR": "telephony",
            "IBERDROLA": "electricity",
        }

        for description, expected_category in examples.items():
            with self.subTest(description=description):
                result = (
                    TransactionClassificationService.classify_description(
                        description
                    )
                )
                self.assertEqual(result.category_label, expected_category)
                self.assertEqual(result.confidence_score, 95)

    def test_import_preserves_rule_engine_input_before_canonicalization(self):
        import pandas as pd

        dataframe = pd.DataFrame(
            [
                {
                    "transaction_date": "2026-12-01",
                    "description": "MERCADONA ONLINE",
                    "amount": 12.5,
                    "is_income": False,
                }
            ]
        )

        transaction, classification = (
            ImportService().dataframe_to_transactions(
                dataframe,
                uuid4(),
            )[0]
        )

        self.assertEqual(classification.confidence_score, 85)
        self.assertEqual(transaction.description, "MERCADONA")
        self.assertEqual(transaction.normalized_description, "MERCADONA")

    @patch("app.services.classification_service.predict_categories")
    def test_ml_is_only_used_for_low_confidence_rule_results(
        self,
        predict_categories,
    ):
        predict_categories.return_value = [("restaurant", 91)]

        results = ClassificationService.classify_descriptions(
            ["MERCADONA", "NORMALIZED UNKNOWN"],
            rule_descriptions=["MERCADONA", "ORIGINAL BANK DESCRIPTION"],
        )

        predict_categories.assert_called_once_with(["NORMALIZED UNKNOWN"])
        self.assertEqual(
            results[0].classification_source,
            ClassificationSource.RULE_ENGINE,
        )
        self.assertEqual(results[0].confidence_score, 95)
        self.assertEqual(
            results[1].classification_source,
            ClassificationSource.ML_MODEL,
        )
        self.assertEqual(results[1].category_label, "restaurant")
        self.assertEqual(results[1].confidence_score, 91)
        self.assertEqual(
            results[1].review_status,
            ReviewStatus.PENDING_REVIEW,
        )

    @patch("app.services.import_service.ClassificationService.classify_descriptions")
    def test_import_classifies_the_final_safe_normalized_description(
        self,
        classify_descriptions,
    ):
        import pandas as pd

        classify_descriptions.return_value = [
            ClassificationCandidate(
                category_label="supermarket",
                confidence_score=95,
                classification_source=ClassificationSource.RULE_ENGINE,
                review_status=ReviewStatus.NOT_REQUIRED,
            )
        ]
        dataframe = pd.DataFrame(
            [
                {
                    "transaction_date": "2026-12-01",
                    "description": "MERCADONA ONLINE",
                    "amount": 12.5,
                    "is_income": False,
                }
            ]
        )

        transaction, _ = ImportService().dataframe_to_transactions(
            dataframe,
            uuid4(),
        )[0]

        classify_descriptions.assert_called_once_with(
            ["MERCADONA"],
            rule_descriptions=["MERCADONA ONLINE"],
        )
        self.assertEqual(transaction.normalized_description, "MERCADONA")

    def test_manual_correction_appends_user_event_and_keeps_history(self):
        transaction_id = uuid4()
        category_id = uuid4()
        user_id = uuid4()
        previous_id = uuid4()
        original_event = object()
        transaction = SimpleNamespace(
            id=transaction_id,
            account_id=uuid4(),
            category_id=uuid4(),
            is_user_verified=False,
            classifications=[original_event],
        )
        service = TransactionService(object())
        service.repository.get_by_id_for_update = AsyncMock(
            return_value=transaction
        )
        service.repository.update = AsyncMock(return_value=transaction)
        service.category_repository.get_by_id = AsyncMock(
            return_value=SimpleNamespace(id=category_id)
        )
        service.classification_repository.get_latest_for_transaction = (
            AsyncMock(return_value=SimpleNamespace(id=previous_id))
        )
        service.classification_repository.add = Mock()
        service._get_account = AsyncMock(
            return_value=SimpleNamespace(user_id=user_id)
        )

        result = asyncio.run(
            service.correct_classification(
                transaction_id,
                category_id,
                user_id,
                "Corrección de prueba",
            )
        )

        event = transaction.classifications[-1]
        self.assertIs(result, transaction)
        self.assertIs(transaction.classifications[0], original_event)
        self.assertEqual(transaction.category_id, category_id)
        self.assertTrue(transaction.is_user_verified)
        self.assertEqual(
            event.classification_source,
            ClassificationSource.USER_CORRECTION,
        )
        self.assertEqual(event.previous_classification_id, previous_id)
        self.assertEqual(event.review_status, ReviewStatus.REVIEWED)
        self.assertIsNone(event.confidence_score)


if __name__ == "__main__":
    unittest.main()
