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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    company_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    registration_number: Mapped[str | None] = mapped_column(
        String(100), unique=True
    )

    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(30))
    website: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(String(100))

    status: Mapped[str] = mapped_column(
        String(30), default="active"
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

    contacts = relationship(
        "VendorContact",
        back_populates="vendor",
        cascade="all, delete-orphan"
    )

    submissions = relationship(
        "VendorSubmission",
        back_populates="vendor"
    )


class VendorContact(Base):
    __tablename__ = "vendor_contacts"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    designation: Mapped[str | None] = mapped_column(
        String(100)
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    phone: Mapped[str | None] = mapped_column(String(30))

    is_primary: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    vendor = relationship(
        "Vendor",
        back_populates="contacts"
    )


class VendorSubmission(Base):
    __tablename__ = "vendor_submissions"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    procurement_id: Mapped[int] = mapped_column(
        ForeignKey("procurements.id", ondelete="CASCADE"),
        nullable=False
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="RESTRICT"),
        nullable=False
    )

    quotation_number: Mapped[str | None] = mapped_column(
        String(100)
    )

    quoted_unit_price: Mapped[float | None] = mapped_column(
        Numeric(12, 2)
    )
    quoted_total_price: Mapped[float | None] = mapped_column(
        Numeric(14, 2)
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="INR"
    )

    delivery_days: Mapped[int | None] = mapped_column(Integer)
    warranty_months: Mapped[int | None] = mapped_column(Integer)

    status: Mapped[str] = mapped_column(
        String(30), default="submitted"
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    procurement = relationship(
        "Procurement",
        back_populates="submissions"
    )

    vendor = relationship(
        "Vendor",
        back_populates="submissions"
    )

    documents = relationship(
        "Document",
        back_populates="vendor_submission"
    )

    requirement_responses = relationship(
        "VendorRequirementResponse",
        back_populates="submission"
    )

    evaluations = relationship(
        "ProcurementEvaluation",
        back_populates="submission"
    )

    __table_args__ = (
        UniqueConstraint(
            "procurement_id",
            "vendor_id",
            name="uq_submission_procurement_vendor"
        ),
        Index(
            "ix_submission_procurement",
            "procurement_id"
        ),
        Index(
            "ix_submission_vendor",
            "vendor_id"
        ),
    )
