import uuid

from sqlalchemy import Boolean
from sqlalchemy import Index
from sqlalchemy import String

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import relationship
from sqlalchemy.orm import mapped_column

from app.database.base import Base

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin
from app.models.mixins.soft_delete import SoftDeleteMixin


class User(
    Base,
    UUIDMixin,
    TimestampMixin,
    SoftDeleteMixin
):

    __tablename__ = "users"

    __table_args__ = (
        Index(
            "ix_users_email",
            "email",
            unique=True
        ),
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    # Relaciones

    preferences = relationship(
        "UserPreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    accounts = relationship(
        "Account",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    goals = relationship(
        "SavingGoal",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    predictions = relationship(
        "Prediction",
        back_populates="user",
        cascade="all, delete-orphan"
    )

   # recommendations = relationship(
   #     "Recommendation",
   #     back_populates="user",
   #     cascade="all, delete-orphan"
   # )

   # audit_logs = relationship(
   #     "AuditLog",
   #     back_populates="user",
   #     cascade="all, delete-orphan"
   # )

    def __repr__(self) -> str:
        return (
            f"User("
            f"id={self.id}, "
            f"email={self.email}"
            f")"
        )