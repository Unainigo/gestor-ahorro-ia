from uuid import UUID

from passlib.context import CryptContext

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.user_preference import UserPreference

from app.schemas.auth import (
    RegisterRequest,
)


pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


class AuthService:

    @staticmethod
    def hash_password(
        password: str,
    ) -> str:

        return pwd_context.hash(password)

    @staticmethod
    def verify_password(
        plain_password: str,
        hashed_password: str,
    ) -> bool:

        return pwd_context.verify(
            plain_password,
            hashed_password
        )

    @staticmethod
    async def get_user_by_email(
        db: AsyncSession,
        email: str,
    ) -> User | None:

        stmt = (
            select(User)
            .where(User.email == email)
        )

        result = await db.execute(stmt)

        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_by_id(
        db: AsyncSession,
        user_id: UUID,
    ) -> User | None:

        stmt = (
            select(User)
            .where(User.id == user_id)
        )

        result = await db.execute(stmt)

        return result.scalar_one_or_none()

    @classmethod
    async def register_user(
        cls,
        db: AsyncSession,
        data: RegisterRequest,
    ) -> User:

        existing_user = (
            await cls.get_user_by_email(
                db,
                data.email
            )
        )

        if existing_user:

            raise ValueError(
                "User already exists"
            )
        try:
            user = User(
                email=data.email,
                password_hash=cls.hash_password(
                    data.password
                ),
                first_name=data.first_name,
                last_name=data.last_name,
            )

            db.add(user)

            await db.flush()

            preferences = UserPreference(
                user_id=user.id
            )

            db.add(preferences)

            await db.commit()

            await db.refresh(user)

            return user
        except Exception:
            await db.rollback()

            raise

    @classmethod
    async def authenticate_user(
        cls,
        db: AsyncSession,
        email: str,
        password: str,
    ) -> User | None:

        user = await cls.get_user_by_email(
            db,
            email
        )

        if user is None:

            return None

        valid_password = (
            cls.verify_password(
                password,
                user.password_hash
            )
        )

        if not valid_password:

            return None

        if not user.is_active:

            return None

        return user