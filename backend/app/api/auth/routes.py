from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db

from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

from app.services.auth_service import (
    AuthService,
)

from app.services.jwt_service import (
    JWTService,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):

    try:

        user = (
            await AuthService.register_user(
                db=db,
                data=request,
            )
        )

        return UserResponse.model_validate(
            user
        )

    except ValueError as ex:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ex),
        )


@router.post(
    "/login",
    response_model=TokenResponse
)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
):

    user = await AuthService.authenticate_user(
        db=db,
        email=request.email,
        password=request.password,
    )

    if user is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    token = JWTService.create_access_token(
        user.id
    )

    return TokenResponse(
        access_token=token
    )
