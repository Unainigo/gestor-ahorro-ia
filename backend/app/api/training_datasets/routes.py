from uuid import UUID

from fastapi import APIRouter
from fastapi import Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.training_dataset_service import TrainingDatasetService


router = APIRouter(
    prefix="/training-datasets",
    tags=["Training Datasets"],
)


@router.get("/export.csv")
async def export_training_dataset(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = TrainingDatasetService(db)
    return StreamingResponse(
        service.stream_csv(current_user.id),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                'attachment; filename="training_dataset.csv"'
            ),
            "Cache-Control": "no-store",
        },
    )
