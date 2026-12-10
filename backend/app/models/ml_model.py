import uuid

from sqlalchemy import Boolean
from sqlalchemy import Enum
from sqlalchemy import Index
from sqlalchemy import String
from sqlalchemy import Text

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.model_type import ModelType

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin
from app.models.mixins.soft_delete import SoftDeleteMixin


class MLModel(
    Base,
    UUIDMixin,
    TimestampMixin,
    SoftDeleteMixin
):

    __tablename__ = "ml_models"

    __table_args__ = (

        Index(
            "ix_ml_models_name",
            "name"
        ),

        Index(
            "ix_ml_models_type",
            "model_type"
        ),

        Index(
            "ix_ml_models_active",
            "is_active"
        ),
    )

    #
    # bert_classifier
    # forecast_model
    #
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    #
    # 1.0.0
    # 1.1.0
    # 2.0.0
    #
    version: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    model_type: Mapped[ModelType] = mapped_column(
        Enum(ModelType),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    model_path: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    framework: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    is_production: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    classifications = relationship(
        "TransactionClassification",
        back_populates="ml_model"
    )

    predictions = relationship(
        "Prediction",
        back_populates="ml_model"
    )

    def __repr__(self) -> str:

        return (
            f"MLModel("
            f"name='{self.name}', "
            f"version='{self.version}'"
            f")"
        )
