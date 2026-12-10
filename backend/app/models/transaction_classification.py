import uuid

from decimal import Decimal

from sqlalchemy import CheckConstraint
from sqlalchemy import Enum
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import Text

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.core.enums.classification_source import ClassificationSource
from app.core.enums.review_status import ReviewStatus

from app.models.mixins.uuid_mixin import UUIDMixin
from app.models.mixins.timestamp import TimestampMixin


class TransactionClassification(
    Base,
    UUIDMixin,
    TimestampMixin
):

    __tablename__ = "transaction_classifications"

    __table_args__ = (

        Index(
            "ix_classification_transaction",
            "transaction_id"
        ),

        Index(
            "ix_classification_review_status",
            "review_status"
        ),

        CheckConstraint(
            "confidence_score IS NULL OR "
            "(confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_confidence_score"
        ),

        CheckConstraint(
            "classification_source IN "
            "('RULE_ENGINE', 'ML_MODEL', 'USER_CORRECTION')",
            name="ck_classification_source"
        ),

        CheckConstraint(
            "review_status IN "
            "('PENDING_REVIEW', 'NOT_REQUIRED', 'REVIEWED')",
            name="ck_classification_review_status"
        ),
    )

    transaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "transactions.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    predicted_category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "categories.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    model_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "ml_models.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    classification_source: Mapped[ClassificationSource] = mapped_column(
        Enum(
            ClassificationSource,
            native_enum=False,
            values_callable=lambda enum_type: [
                member.value for member in enum_type
            ],
        ),
        nullable=False
    )

    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(
            ReviewStatus,
            native_enum=False,
            values_callable=lambda enum_type: [
                member.value for member in enum_type
            ],
        ),
        nullable=False
    )

    corrected_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    correction_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    previous_classification_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "transaction_classifications.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    transaction = relationship(
        "Transaction",
        back_populates="classifications"
    )

    predicted_category = relationship(
        "Category"
    )

    corrected_by_user = relationship(
        "User"
    )

    previous_classification = relationship(
        "TransactionClassification",
        remote_side="TransactionClassification.id",
        uselist=False
    )

    ml_model = relationship(
        "MLModel",
        back_populates="classifications"
    )

    def __repr__(self) -> str:

        return (
            f"TransactionClassification("
            f"id={self.id}, "
            f"confidence={self.confidence_score}"
            f")"
        )