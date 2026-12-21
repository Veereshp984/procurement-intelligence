
from sqlalchemy import (
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RequirementEvaluation(Base):
    __tablename__ = "requirement_evaluations"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    evaluation_id: Mapped[int] = mapped_column(
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False
    )

    requirement_id: Mapped[int] = mapped_column(
        ForeignKey("procurement_requirements.id", ondelete="CASCADE"),
        nullable=False
    )

    extracted_data_id: Mapped[int | None] = mapped_column(
        ForeignKey("extracted_vendor_data.id", ondelete="SET NULL"),
        nullable=True
    )

    result: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    expected_value: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    actual_value: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    evidence_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
