import uuid

from decimal import Decimal

from sqlalchemy import CheckConstraint
from sqlalchemy import Enum
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import String

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.account_type import AccountType
from app.core.enums.currency import Currency

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin
from app.models.mixins.soft_delete import SoftDeleteMixin


class Account(
    Base,
    UUIDMixin,
    TimestampMixin,
    SoftDeleteMixin
):

    __tablename__ = "accounts"

    __table_args__ = (
        Index(
            "ix_accounts_user_id",
            "user_id"
        ),
        Index(
            "ix_accounts_bank_name",
            "bank_name"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    bank_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    iban: Mapped[str | None] = mapped_column(
        String(34),
        nullable=True
    )

    account_type: Mapped[AccountType] = mapped_column(
        Enum(AccountType),
        nullable=False
    )

    currency: Mapped[Currency] = mapped_column(
        Enum(Currency),
        nullable=False,
        default=Currency.EUR
    )

    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=0
    )

    is_active: Mapped[bool] = mapped_column(
        nullable=False,
        default=True
    )

    user = relationship(
        "User",
        back_populates="accounts"
    )

    transactions = relationship(
        "Transaction",
        back_populates="account",
        cascade="all, delete-orphan"
    )

    external_account_id: Mapped[str | None] = mapped_column(
    String(255),
    nullable=True,
    unique=True
    )

    def __repr__(self) -> str:
        return (
            f"Account("
            f"id={self.id}, "
            f"name={self.name}, "
            f"bank={self.bank_name}"
            f")"
        )
