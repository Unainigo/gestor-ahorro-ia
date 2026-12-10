import unittest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.repositories.training_dataset_repository import (
    TrainingDatasetRepository,
)


class TrainingDatasetRepositoryPostgresTests(unittest.IsolatedAsyncioTestCase):
    async def test_query_returns_no_rows_for_unknown_user(self):
        async with AsyncSessionLocal() as db:
            repository = TrainingDatasetRepository(db)
            rows = [
                row
                async for row in repository.stream_rows(uuid4())
            ]

        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
