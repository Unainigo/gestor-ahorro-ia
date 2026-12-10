from uuid import UUID

from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from fastapi.security import HTTPAuthorizationCredentials
from fastapi.security import HTTPBearer

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db

from app.models.user import User

from app.services.auth_service import AuthService
from app.services.jwt_service import JWTService


security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        security
    ),
    db: AsyncSession = Depends(
        get_db
    ),
) -> User:

    try:

        token = credentials.credentials

        user_id: UUID = (
            JWTService.get_user_id(
                token
            )
        )

        user = (
            await AuthService.get_user_by_id(
                db=db,
                user_id=user_id
            )
        )

        if user is None:

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        return user

    except ValueError:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )