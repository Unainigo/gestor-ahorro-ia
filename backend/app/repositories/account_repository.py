from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from datetime import datetime
from datetime import UTC


class AccountRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, account: Account) -> Account:

        self.db.add(account)

        await self.db.commit()
        await self.db.refresh(account)

        return account

    async def get_by_id(
        self,
        account_id: UUID,
        user_id: UUID,
    ) -> Account | None:

        query = (
            select(Account)
            .where(
                Account.id == account_id,
                Account.user_id == user_id,
                Account.deleted_at.is_(None)
            )
        )

        result = await self.db.execute(query)

        return result.scalar_one_or_none()

    async def get_all_by_user(
        self,
        user_id: UUID,
    ) -> list[Account]:

        query = (
            select(Account)
            .where(
                Account.user_id == user_id,
                Account.deleted_at.is_(None)
            )
        )

        result = await self.db.execute(query)

        return list(result.scalars().all())

    async def update(
        self,
        account: Account,
    ) -> Account:

        await self.db.commit()
        await self.db.refresh(account)

        return account

    async def delete(
        self,
        account: Account,
    ) -> None:

        account.deleted_at = datetime.now(UTC)

        await self.db.commit()