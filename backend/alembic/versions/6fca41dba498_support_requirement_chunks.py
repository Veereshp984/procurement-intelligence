"""support requirement chunks

Revision ID: 6fca41dba498
Revises: 07a36668f891
Create Date: 2026-12-06 19:26:08.448530

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6fca41dba498'
down_revision: Union[str, Sequence[str], None] = '07a36668f891'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None




def upgrade() -> None:
    op.add_column(
        "document_chunks",
        sa.Column("requirement_id", sa.Integer(), nullable=True)
    )

    op.alter_column(
        "document_chunks",
        "document_id",
        existing_type=sa.INTEGER(),
        nullable=True
    )

    op.create_index(
        "ix_document_chunks_requirement_id",
        "document_chunks",
        ["requirement_id"],
        unique=False
    )

    op.create_unique_constraint(
        "uq_requirement_chunk_index",
        "document_chunks",
        ["requirement_id", "chunk_index"]
    )

    op.create_foreign_key(
        "fk_document_chunks_requirement_id_procurement_requirements",
        "document_chunks",
        "procurement_requirements",
        ["requirement_id"],
        ["id"],
        ondelete="CASCADE"
    )

    op.create_check_constraint(
        "ck_document_chunk_single_source",
        "document_chunks",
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
        """
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_document_chunk_single_source",
        "document_chunks",
        type_="check"
    )

    op.drop_constraint(
        "fk_document_chunks_requirement_id_procurement_requirements",
        "document_chunks",
        type_="foreignkey"
    )

    op.drop_constraint(
        "uq_requirement_chunk_index",
        "document_chunks",
        type_="unique"
    )

    op.drop_index(
        "ix_document_chunks_requirement_id",
        table_name="document_chunks"
    )

    op.alter_column(
        "document_chunks",
        "document_id",
        existing_type=sa.INTEGER(),
        nullable=False
    )

    op.drop_column("document_chunks", "requirement_id")
