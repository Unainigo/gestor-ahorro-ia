from sqlalchemy import String

from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


class AuditMixin:

    created_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )