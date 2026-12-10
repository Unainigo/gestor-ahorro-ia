from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums.account_type import AccountType
from app.core.enums.currency import Currency


class AccountBase(BaseModel):
    name: str = Field(..., max_length=100)
    bank_name: str | None = None
    account_type: AccountType
    currency: Currency = Currency.EUR


class AccountCreate(AccountBase):
    current_balance: Decimal = Decimal("0.00")


class AccountUpdate(BaseModel):
    name: str | None = None
    bank_name: str | None = None
    account_type: AccountType | None = None
    currency: Currency | None = None
    current_balance: Decimal | None = None
    is_active: bool | None = None


class AccountResponse(AccountBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID

    current_balance: Decimal
    is_active: bool