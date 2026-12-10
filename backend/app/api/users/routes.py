from fastapi import APIRouter
from fastapi import Depends

from app.models.user import User

from app.schemas.auth import UserResponse

from app.api.auth.dependencies import (
    get_current_user
)


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get(
    "/me",
    response_model=UserResponse
)
async def get_me(
    current_user: User = Depends(
        get_current_user
    ),
):

    return UserResponse.model_validate(
        current_user
    )