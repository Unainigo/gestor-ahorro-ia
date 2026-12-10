import csv
from collections.abc import AsyncIterator
from io import StringIO
from uuid import UUID

from app.repositories.training_dataset_repository import (
    TrainingDatasetRepository,
)
from app.schemas.training_dataset import TrainingDatasetRow


class TrainingDatasetService:
    CSV_COLUMNS = (
        "normalized_description",
        "category_id",
        "training_label",
        "classification_source",
        "confidence_score",
        "occurrence_count",
    )

    def __init__(self, db):
        self.repository = TrainingDatasetRepository(db)

    async def stream_csv(
        self,
        user_id: UUID,
    ) -> AsyncIterator[str]:
        buffer = StringIO(newline="")
        writer = csv.writer(buffer, lineterminator="\r\n")

        writer.writerow(self.CSV_COLUMNS)
        yield buffer.getvalue()

        async for record in self.repository.stream_rows(user_id):
            row = TrainingDatasetRow.model_validate(record)
            buffer.seek(0)
            buffer.truncate(0)
            writer.writerow(
                (
                    row.normalized_description,
                    str(row.category_id),
                    row.training_label,
                    row.classification_source.value,
                    (
                        format(row.confidence_score, "f")
                        if row.confidence_score is not None
                        else ""
                    ),
                    row.occurrence_count,
                )
            )
            yield buffer.getvalue()
