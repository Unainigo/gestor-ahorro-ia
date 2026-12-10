import uuid

from decimal import Decimal

from sqlalchemy import Enum
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.prediction_type import (
    PredictionType
)

from app.core.enums.prediction_horizon import (
    PredictionHorizon
)

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin


class Prediction(
    Base,
    UUIDMixin,
    TimestampMixin
):

    __tablename__ = "predictions"

    __table_args__ = (

        Index(
            "ix_predictions_user",
            "user_id"
        ),

        Index(
            "ix_predictions_horizon",
            "horizon"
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

    ml_model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "ml_models.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    prediction_type: Mapped[
        PredictionType
    ] = mapped_column(
        Enum(PredictionType),
        nullable=False
    )

    horizon: Mapped[
        PredictionHorizon
    ] = mapped_column(
        Enum(PredictionHorizon),
        nullable=False
    )

    predicted_amount: Mapped[
        Decimal
    ] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    confidence_score: Mapped[
        Decimal | None
    ] = mapped_column(
        Numeric(5, 4),
        nullable=True
    )

    user = relationship(
        "User",
        back_populates="predictions"
    )

    ml_model = relationship(
        "MLModel",
        back_populates="predictions"
    )

    def __repr__(self) -> str:

        return (
            f"Prediction("
            f"id={self.id}, "
            f"horizon={self.horizon}, "
            f"amount={self.predicted_amount}"
            f")"
        )