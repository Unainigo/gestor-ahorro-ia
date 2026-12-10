from datetime import datetime
from datetime import timedelta
from datetime import timezone
from uuid import UUID

from jose import JWTError
from jose import jwt

from app.core.config import settings


class JWTService:

    @staticmethod
    def create_access_token(
        user_id: UUID,
    ) -> str:

        expire = (
            datetime.now(timezone.utc)
            + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )
        )

        payload = {
            "sub": str(user_id),
            "exp": expire,
            "type": "access"
        }

        token = jwt.encode(
            payload,
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )

        return token

    @staticmethod
    def decode_token(
        token: str,
    ) -> dict:

        try:

            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=[
                    settings.ALGORITHM
                ]
            )

            return payload

        except JWTError:

            raise ValueError(
                "Invalid or expired token"
            )

    @staticmethod
    def get_user_id(
        token: str,
    ) -> UUID:

        payload = JWTService.decode_token(
            token
        )

        user_id = payload.get("sub")

        if user_id is None:

            raise ValueError(
                "Token does not contain subject"
            )

        return UUID(user_id)