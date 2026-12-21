
from sqlalchemy import (
    Integer,
    Float,
    Text,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Evaluation(Base):
    __tablename__ = "evaluations"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "vendor_id",
            name="uq_session_vendor_evaluation"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    session_id: Mapped[int] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("session_vendors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    overall_score: Mapped[float | None] = mapped_column(Float)
    technical_score: Mapped[float | None] = mapped_column(Float)
    commercial_score: Mapped[float | None] = mapped_column(Float)
    delivery_score: Mapped[float | None] = mapped_column(Float)
    warranty_score: Mapped[float | None] = mapped_column(Float)

    summary: Mapped[str | None] = mapped_column(Text)
    recommendation: Mapped[str | None] = mapped_column(String(50))

    evaluated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
