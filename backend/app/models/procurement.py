from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    Boolean,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Procurement(Base):
    __tablename__ = "procurements"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )
    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(100))

    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    budget_per_unit: Mapped[float | None] = mapped_column(
        Numeric(12, 2)
    )
    total_budget: Mapped[float | None] = mapped_column(
        Numeric(14, 2)
    )
    currency: Mapped[str] = mapped_column(
        String(3), default="INR"
    )

    status: Mapped[str] = mapped_column(
        String(30), default="draft"
    )
    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    documents = relationship(
        "Document",
        back_populates="procurement"
    )

    submissions = relationship(
        "VendorSubmission",
        back_populates="procurement"
    )

    reports = relationship(
        "Report",
        back_populates="procurement"
    )


# class ProcurementRequirement(Base):
#     __tablename__ = "procurement_requirements"

#     id: Mapped[int] = mapped_column(
#         Integer, primary_key=True, index=True
#     )

#     procurement_id: Mapped[int] = mapped_column(
#         ForeignKey("procurements.id", ondelete="CASCADE"),
#         nullable=False
#     )

#     name: Mapped[str] = mapped_column(
#         String(150), nullable=False
#     )
#     description: Mapped[str | None] = mapped_column(Text)

#     category: Mapped[str] = mapped_column(
#         String(50), default="technical"
#     )

#     operator: Mapped[str] = mapped_column(
#         String(20), default=">="
#     )
#     expected_value: Mapped[str] = mapped_column(
#         String(255), nullable=False
#     )
#     unit: Mapped[str | None] = mapped_column(String(50))

#     is_mandatory: Mapped[bool] = mapped_column(
#         Boolean, default=True
#     )
#     weight: Mapped[float] = mapped_column(
#         Numeric(5, 2), default=1
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         default=lambda: datetime.now(timezone.utc)
#     )

#     procurement = relationship(
#         "Procurement",
#         back_populates="requirements"
#     )

#     vendor_responses = relationship(
#         "VendorRequirementResponse",
#         back_populates="requirement"
#     )

#     __table_args__ = (
#         Index(
#             "ix_requirement_procurement",
#             "procurement_id"
#         ),
#     )
