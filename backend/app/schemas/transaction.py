from uuid import UUID
from datetime import date
from decimal import Decimal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from app.core.enums.currency import Currency
from app.schemas.classification import (
    TransactionClassificationResponse,
)


class TransactionBase(BaseModel):
    account_id: UUID
    transaction_date: date
    description: str
    amount: Decimal
    currency: Currency = Currency.EUR
    is_income: bool = False
    notes: str | None = None


class TransactionCreate(TransactionBase):
    external_transaction_id: str | None = None
    normalized_description: str | None = None


class TransactionUpdate(BaseModel):
    transaction_date: date | None = None
    description: str | None = None
    amount: Decimal | None = None
    currency: Currency | None = None
    is_income: bool | None = None
    notes: str | None = None
    external_transaction_id: str | None = None

class TransactionResponse(TransactionBase):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: UUID
    category_id: UUID | None = None
    normalized_description: str | None = None
    is_user_verified: bool
    external_transaction_id: str | None = None
    classifications: list[TransactionClassificationResponse] = Field(
        default_factory=list
    )
