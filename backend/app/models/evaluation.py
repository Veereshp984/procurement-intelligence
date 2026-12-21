from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class VendorRequirementResponse(Base):
    __tablename__ = "vendor_requirement_responses"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    submission_id: Mapped[int] = mapped_column(
        ForeignKey("vendor_submissions.id", ondelete="CASCADE"),
        nullable=False
    )

    requirement_id: Mapped[int] = mapped_column(
        ForeignKey("procurement_requirements.id", ondelete="CASCADE"),
        nullable=False
    )

    extracted_value: Mapped[str | None] = mapped_column(
        String(255)
    )

    normalized_value: Mapped[str | None] = mapped_column(
        String(255)
    )

    unit: Mapped[str | None] = mapped_column(String(50))

    evidence_text: Mapped[str | None] = mapped_column(Text)

    page_number: Mapped[int | None] = mapped_column(Integer)

    confidence_score: Mapped[float | None] = mapped_column(
        Numeric(5, 4)
    )

    status: Mapped[str] = mapped_column(
        String(30), default="extracted"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    submission = relationship(
        "VendorSubmission",
        back_populates="requirement_responses"
    )

    requirement = relationship(
        "ProcurementRequirement",
        back_populates="vendor_responses"
    )

    __table_args__ = (
        Index("ix_response_submission", "submission_id"),
        Index("ix_response_requirement", "requirement_id"),
    )


class ProcurementEvaluation(Base):
    __tablename__ = "procurement_evaluations"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    submission_id: Mapped[int] = mapped_column(
        ForeignKey("vendor_submissions.id", ondelete="CASCADE"),
        nullable=False
    )

    overall_score: Mapped[float | None] = mapped_column(
        Numeric(6, 2)
    )

    technical_score: Mapped[float | None] = mapped_column(
        Numeric(6, 2)
    )

    commercial_score: Mapped[float | None] = mapped_column(
        Numeric(6, 2)
    )

    recommendation: Mapped[str | None] = mapped_column(
        String(50)
    )

    summary: Mapped[str | None] = mapped_column(Text)

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    submission = relationship(
        "VendorSubmission",
        back_populates="evaluations"
    )

    # requirement_evaluations = relationship(
    #     "RequirementEvaluation",
    #     back_populates="evaluation",
    #     cascade="all, delete-orphan"
    # )

    reports = relationship(
        "Report",
        back_populates="evaluation"
    )


# class RequirementEvaluation(Base):
#     __tablename__ = "requirement_evaluations"

#     id: Mapped[int] = mapped_column(
#         Integer, primary_key=True
#     )

#     evaluation_id: Mapped[int] = mapped_column(
#         ForeignKey("procurement_evaluations.id", ondelete="CASCADE"),
#         nullable=False
#     )

#     requirement_id: Mapped[int] = mapped_column(
#         ForeignKey("procurement_requirements.id", ondelete="RESTRICT"),
#         nullable=False
#     )

#     response_id: Mapped[int | None] = mapped_column(
#         ForeignKey(
#             "vendor_requirement_responses.id",
#             ondelete="SET NULL"
#         )
#     )

#     result: Mapped[str] = mapped_column(
#         String(30), nullable=False
#     )

#     expected_value: Mapped[str | None] = mapped_column(
#         String(255)
#     )

#     actual_value: Mapped[str | None] = mapped_column(
#         String(255)
#     )

#     explanation: Mapped[str | None] = mapped_column(Text)

#     evidence_text: Mapped[str | None] = mapped_column(Text)

#     evaluation = relationship(
#         "ProcurementEvaluation",
#         back_populates="requirement_evaluations"
#     )

#     __table_args__ = (
#         Index("ix_req_eval_evaluation", "evaluation_id"),
#         Index("ix_req_eval_requirement", "requirement_id"),
#     )
