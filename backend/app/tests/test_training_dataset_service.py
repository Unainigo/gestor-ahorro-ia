import asyncio
import csv
from io import StringIO
import unittest
from uuid import uuid4

from app.core.enums.classification_source import ClassificationSource
from app.services.training_dataset_service import TrainingDatasetService


class StubTrainingDatasetRepository:
    def __init__(self, rows):
        self.rows = rows

    async def stream_rows(self, user_id):
        for row in self.rows:
            yield row


class TrainingDatasetServiceTests(unittest.TestCase):
    def test_streams_escaped_rows_and_empty_manual_confidence(self):
        category_id = uuid4()
        service = TrainingDatasetService(object())
        service.repository = StubTrainingDatasetRepository(
            [
                {
                    "normalized_description": 'MERCADONA, "ONLINE"',
                    "category_id": category_id,
                    "training_label": "supermarket",
                    "classification_source": ClassificationSource.USER_CORRECTION,
                    "confidence_score": None,
                    "occurrence_count": 3,
                }
            ]
        )

        async def collect():
            return [
                chunk
                async for chunk in service.stream_csv(uuid4())
            ]

        chunks = asyncio.run(collect())
        parsed_rows = list(csv.DictReader(StringIO("".join(chunks))))

        self.assertEqual(
            parsed_rows[0]["normalized_description"],
            'MERCADONA, "ONLINE"',
        )
        self.assertEqual(parsed_rows[0]["category_id"], str(category_id))
        self.assertEqual(parsed_rows[0]["training_label"], "supermarket")
        self.assertEqual(
            parsed_rows[0]["classification_source"],
            "USER_CORRECTION",
        )
        self.assertEqual(parsed_rows[0]["confidence_score"], "")
        self.assertEqual(parsed_rows[0]["occurrence_count"], "3")

    def test_streams_header_when_repository_has_no_rows(self):
        service = TrainingDatasetService(object())
        service.repository = StubTrainingDatasetRepository([])

        async def collect():
            return [
                chunk
                async for chunk in service.stream_csv(uuid4())
            ]

        chunks = asyncio.run(collect())

        self.assertEqual(
            "".join(chunks).splitlines(),
            [
                "normalized_description,category_id,training_label,"
                "classification_source,confidence_score,occurrence_count"
            ],
        )


if __name__ == "__main__":
    unittest.main()
