"""add embeddings to document chunks

Revision ID: 07a36668f891
Revises: 4168c6c1b224
Create Date: 2026-12-03 16:47:05.159974

"""
from typing import Sequence, Union
from pgvector.sqlalchemy import Vector
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '07a36668f891'
down_revision: Union[str, Sequence[str], None] = '4168c6c1b224'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "document_chunks",
        sa.Column("embedding", Vector(768), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("document_chunks", "embedding")