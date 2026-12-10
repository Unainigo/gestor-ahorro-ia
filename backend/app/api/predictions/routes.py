from uuid import UUID

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from app.api.auth.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.forecast import ForecastResponse
from app.services.forecast_service import ForecastService


router = APIRouter(
    prefix="/predictions",
    tags=["Predictions"],
)


@router.get(
    "/forecast",
    response_model=ForecastResponse,
)
async def get_forecast(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db),
) -> ForecastResponse:
    service = ForecastService(db)
    try:
        return await service.get_account_forecast(
            account_id,
            current_user.id,
        )
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
