import uuid

from datetime import date
from decimal import Decimal

from sqlalchemy import Enum
from sqlalchemy import ForeignKey
from sqlalchemy import Numeric
from sqlalchemy import String

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.goal_status import (
    GoalStatus
)

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin


class SavingGoal(
    Base,
    UUIDMixin,
    TimestampMixin
):

    __tablename__ = "saving_goals"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    target_amount: Mapped[
        Decimal
    ] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    current_amount: Mapped[
        Decimal
    ] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=0
    )

    target_date: Mapped[date] = mapped_column(
        nullable=False
    )

    status: Mapped[
        GoalStatus
    ] = mapped_column(
        Enum(GoalStatus),
        nullable=False,
        default=GoalStatus.ACTIVE
    )

    user = relationship(
        "User",
        back_populates="goals"
    )

    @property
    def progress_percentage(self):

        if self.target_amount == 0:
            return 0

        return round(
            (
                self.current_amount
                / self.target_amount
            ) * 100,
            2
        )

    def __repr__(self) -> str:

        return (
            f"SavingGoal("
            f"id={self.id}, "
            f"name={self.name}"
            f")"
        )