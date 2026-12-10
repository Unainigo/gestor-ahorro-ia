from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.repositories.account_repository import AccountRepository
from app.schemas.account import (
    AccountCreate,
    AccountUpdate,
)


class AccountService:

    def __init__(self, db: AsyncSession):
        self.repository = AccountRepository(db)

    async def create_account(
        self,
        user_id: UUID,
        data: AccountCreate,
    ) -> Account:

        account = Account(
            user_id=user_id,
            name=data.name,
            bank_name=data.bank_name,
            account_type=data.account_type,
            currency=data.currency,
            current_balance=data.current_balance,
        )

        return await self.repository.create(account)

    async def get_accounts(
        self,
        user_id: UUID,
    ):

        return await self.repository.get_all_by_user(user_id)

    async def update_account(
        self,
        account_id: UUID,
        user_id: UUID,
        data: AccountUpdate,
    ):

        account = await self.repository.get_by_id(
            account_id,
            user_id,
        )

        if not account:
            return None

        update_data = data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(account, field, value)

        return await self.repository.update(account)

    async def delete_account(
        self,
        account_id: UUID,
        user_id: UUID,
    ) -> bool:

        account = await self.repository.get_by_id(
            account_id,
            user_id,
        )

        if not account:
            return False

        await self.repository.delete(account)

        return True