import uuid

from sqlalchemy import Boolean
from sqlalchemy import CheckConstraint
from sqlalchemy import Enum
from sqlalchemy import Index
from sqlalchemy import String
from sqlalchemy import Text

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base

from app.core.enums.category_type import CategoryType

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin
from app.models.mixins.soft_delete import SoftDeleteMixin


class Category(
    Base,
    UUIDMixin,
    TimestampMixin,
    SoftDeleteMixin
):
    __tablename__ = "categories"

    __table_args__ = (

        Index(
            "ix_categories_training_label",
            "training_label",
            unique=True
        ),

        CheckConstraint(
            "length(name) > 0",
            name="ck_category_name_not_empty"
        ),

        CheckConstraint(
            "length(training_label) > 0",
            name="ck_category_training_label_not_empty"
        ),
    )

    # Nombre visible para el usuario
    #
    # Ejemplo:
    # Alimentación
    # Transporte
    # Ocio
    #
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    # Etiqueta utilizada por IA
    #
    # Ejemplo:
    # food
    # transport
    # leisure
    #
    training_label: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    category_type: Mapped[CategoryType] = mapped_column(
        Enum(CategoryType),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    ine_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    ine_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True
    )

    color: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="#1976D2"
    )

    icon: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="category"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    # Categorías creadas por el sistema
    # o definidas por el usuario
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    transactions = relationship(
        "Transaction",
        back_populates="category"
    )

    def __repr__(self) -> str:

        return (
            f"Category("
            f"id={self.id}, "
            f"name='{self.name}', "
            f"label='{self.training_label}'"
            f")"
        )