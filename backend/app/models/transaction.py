import uuid

from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import Enum

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.currency import Currency

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin
from app.models.mixins.soft_delete import SoftDeleteMixin


class Transaction(
    Base,
    UUIDMixin,
    TimestampMixin,
    SoftDeleteMixin
):

    __tablename__ = "transactions"

    __table_args__ = (

        Index(
            "ix_transactions_account_date",
            "account_id",
            "transaction_date"
        ),

        Index(
            "ix_transactions_category",
            "category_id"
        ),
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "accounts.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    #
    # Categoría FINAL
    # Puede ser:
    # - asignada por IA
    # - corregida por usuario
    #
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "categories.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    transaction_date: Mapped[date] = mapped_column(
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    normalized_description: Mapped[str | None] = mapped_column(
        String(500)
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    currency: Mapped[Currency] = mapped_column(
    Enum(Currency),
    nullable=False,
    default=Currency.EUR
    )

    is_income: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    is_user_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    notes: Mapped[str | None] = mapped_column(
        Text
    )

    source_file: Mapped[str | None] = mapped_column(
        String(255)
    )

    external_transaction_id: Mapped[str | None] = mapped_column(
        String(255),
        unique=True
    )

    account = relationship(
        "Account",
        back_populates="transactions"
    )

    category = relationship(
        "Category",
        back_populates="transactions"
    )

    classifications = relationship(
        "TransactionClassification",
        back_populates="transaction",
        order_by="TransactionClassification.created_at",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:

        return (
            f"Transaction("
            f"id={self.id}, "
            f"amount={self.amount}"
            f")"
        )