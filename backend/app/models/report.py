from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    procurement_id: Mapped[int] = mapped_column(
        ForeignKey("procurements.id", ondelete="CASCADE"),
        nullable=False
    )

    evaluation_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "procurement_evaluations.id",
            ondelete="SET NULL"
        )
    )

    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    report_type: Mapped[str] = mapped_column(
        String(50), default="evaluation"
    )

    file_path: Mapped[str | None] = mapped_column(
        String(500)
    )

    status: Mapped[str] = mapped_column(
        String(30), default="generated"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    procurement = relationship(
        "Procurement",
        back_populates="reports"
    )

    evaluation = relationship(
        "ProcurementEvaluation",
        back_populates="reports"
    )

    __table_args__ = (
        Index("ix_report_procurement", "procurement_id"),
    )
