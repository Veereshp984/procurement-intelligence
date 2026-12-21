
from sqlalchemy import (
    Integer,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
    CheckConstraint,
    func
)
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_document_chunk_index"
        ),
        UniqueConstraint(
            "requirement_id",
            "chunk_index",
            name="uq_requirement_chunk_index"
        ),
        CheckConstraint(
            """
            (
                document_id IS NOT NULL
                AND requirement_id IS NULL
            )
            OR
            (
                document_id IS NULL
                AND requirement_id IS NOT NULL
            )
            """,
            name="ck_document_chunk_single_source"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    requirement_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "procurement_requirements.id",
            ondelete="CASCADE"
        ),
        nullable=True,
        index=True
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    page_start: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    page_end: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    chunk_metadata: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True
    )

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(768),
        nullable=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    document = relationship(
    "Document",
    back_populates="chunks"
)