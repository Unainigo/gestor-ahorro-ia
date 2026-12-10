from sqlalchemy import Boolean
from sqlalchemy import ForeignKey
from sqlalchemy import String

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from sqlalchemy import Enum

from app.database.base import Base

from app.core.enums.currency import Currency

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin


class UserPreference(
    Base,
    UUIDMixin,
    TimestampMixin
):

    __tablename__ = "user_preferences"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        unique=True
    )

    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="es"
    )

    currency: Mapped[Currency] = mapped_column(
    Enum(Currency),
    nullable=False,
    default=Currency.EUR
)

    dark_mode: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    email_notifications: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    recommendation_notifications: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    forecast_notifications: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    user = relationship(
        "User",
        back_populates="preferences"
    )

    def __repr__(self) -> str:
        return (
            f"UserPreference("
            f"user_id={self.user_id}"
            f")"
        )