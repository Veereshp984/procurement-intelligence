
"""add procurement vendor evaluation and rag tables

Revision ID: 5b9dc166bba4
Revises: b005056480cd
Create Date: 2026-12-02 14:28:44.843632

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '5b9dc166bba4'
down_revision: Union[str, Sequence[str], None] = 'b005056480cd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        'procurements',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('budget_per_unit', sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column('total_budget', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('currency', sa.String(length=3), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('deadline', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        op.f('ix_procurements_id'),
        'procurements',
        ['id'],
        unique=False
    )

    op.create_table(
        'vendors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_name', sa.String(length=255), nullable=False),
        sa.Column('registration_number', sa.String(length=100), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('phone', sa.String(length=30), nullable=True),
        sa.Column('website', sa.String(length=255), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('country', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('registration_number')
    )

    op.create_index(
        op.f('ix_vendors_id'),
        'vendors',
        ['id'],
        unique=False
    )

    op.create_table(
        'procurement_requirements',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('procurement_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('operator', sa.String(length=20), nullable=False),
        sa.Column('expected_value', sa.String(length=255), nullable=False),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('is_mandatory', sa.Boolean(), nullable=False),
        sa.Column('weight', sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['procurement_id'],
            ['procurements.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        op.f('ix_procurement_requirements_id'),
        'procurement_requirements',
        ['id'],
        unique=False
    )

    op.create_index(
        'ix_requirement_procurement',
        'procurement_requirements',
        ['procurement_id'],
        unique=False
    )

    op.create_table(
        'vendor_contacts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('vendor_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('designation', sa.String(length=100), nullable=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('phone', sa.String(length=30), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ['vendor_id'],
            ['vendors.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'vendor_submissions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('procurement_id', sa.Integer(), nullable=False),
        sa.Column('vendor_id', sa.Integer(), nullable=False),
        sa.Column('quotation_number', sa.String(length=100), nullable=True),
        sa.Column('quoted_unit_price', sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column('quoted_total_price', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('currency', sa.String(length=3), nullable=False),
        sa.Column('delivery_days', sa.Integer(), nullable=True),
        sa.Column('warranty_months', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['procurement_id'],
            ['procurements.id'],
            ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['vendor_id'],
            ['vendors.id'],
            ondelete='RESTRICT'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'procurement_id',
            'vendor_id',
            name='uq_submission_procurement_vendor'
        )
    )

    op.create_index(
        'ix_submission_procurement',
        'vendor_submissions',
        ['procurement_id'],
        unique=False
    )

    op.create_index(
        'ix_submission_vendor',
        'vendor_submissions',
        ['vendor_id'],
        unique=False
    )

    op.create_index(
        op.f('ix_vendor_submissions_id'),
        'vendor_submissions',
        ['id'],
        unique=False
    )

    op.create_table(
        'procurement_evaluations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('submission_id', sa.Integer(), nullable=False),
        sa.Column('overall_score', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('technical_score', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('commercial_score', sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column('recommendation', sa.String(length=50), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['submission_id'],
            ['vendor_submissions.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'vendor_requirement_responses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('submission_id', sa.Integer(), nullable=False),
        sa.Column('requirement_id', sa.Integer(), nullable=False),
        sa.Column('extracted_value', sa.String(length=255), nullable=True),
        sa.Column('normalized_value', sa.String(length=255), nullable=True),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('evidence_text', sa.Text(), nullable=True),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('confidence_score', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['requirement_id'],
            ['procurement_requirements.id'],
            ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['submission_id'],
            ['vendor_submissions.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_response_requirement',
        'vendor_requirement_responses',
        ['requirement_id'],
        unique=False
    )

    op.create_index(
        'ix_response_submission',
        'vendor_requirement_responses',
        ['submission_id'],
        unique=False
    )

    op.create_table(
        'document_chunks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('page_start', sa.Integer(), nullable=True),
        sa.Column('page_end', sa.Integer(), nullable=True),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['document_id'],
            ['documents.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_chunk_document',
        'document_chunks',
        ['document_id'],
        unique=False
    )

    op.create_table(
        'document_processing_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=False),
        sa.Column('job_type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['document_id'],
            ['documents.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_processing_document',
        'document_processing_jobs',
        ['document_id'],
        unique=False
    )

    op.create_index(
        'ix_processing_status',
        'document_processing_jobs',
        ['status'],
        unique=False
    )

    op.create_table(
        'reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('procurement_id', sa.Integer(), nullable=False),
        sa.Column('evaluation_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('report_type', sa.String(length=50), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['evaluation_id'],
            ['procurement_evaluations.id'],
            ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(
            ['procurement_id'],
            ['procurements.id'],
            ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_report_procurement',
        'reports',
        ['procurement_id'],
        unique=False
    )

    op.create_table(
        'requirement_evaluations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('evaluation_id', sa.Integer(), nullable=False),
        sa.Column('requirement_id', sa.Integer(), nullable=False),
        sa.Column('response_id', sa.Integer(), nullable=True),
        sa.Column('result', sa.String(length=30), nullable=False),
        sa.Column('expected_value', sa.String(length=255), nullable=True),
        sa.Column('actual_value', sa.String(length=255), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('evidence_text', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ['evaluation_id'],
            ['procurement_evaluations.id'],
            ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['requirement_id'],
            ['procurement_requirements.id'],
            ondelete='RESTRICT'
        ),
        sa.ForeignKeyConstraint(
            ['response_id'],
            ['vendor_requirement_responses.id'],
            ondelete='SET NULL'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_req_eval_evaluation',
        'requirement_evaluations',
        ['evaluation_id'],
        unique=False
    )

    op.create_index(
        'ix_req_eval_requirement',
        'requirement_evaluations',
        ['requirement_id'],
        unique=False
    )

    # Update the existing documents table.

    op.add_column(
        'documents',
        sa.Column('procurement_id', sa.Integer(), nullable=True)
    )

    op.add_column(
        'documents',
        sa.Column('vendor_submission_id', sa.Integer(), nullable=True)
    )

    op.add_column(
        'documents',
        sa.Column('extracted_text', sa.Text(), nullable=True)
    )

    op.alter_column(
        'documents',
        'uploaded_at',
        existing_type=postgresql.TIMESTAMP(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False
    )

    op.create_index(
        'ix_document_procurement',
        'documents',
        ['procurement_id'],
        unique=False
    )

    op.create_index(
        'ix_document_submission',
        'documents',
        ['vendor_submission_id'],
        unique=False
    )

    # Named foreign keys (corrected).

    op.create_foreign_key(
        'fk_documents_procurement_id',
        'documents',
        'procurements',
        ['procurement_id'],
        ['id'],
        ondelete='CASCADE'
    )

    op.create_foreign_key(
        'fk_documents_vendor_submission_id',
        'documents',
        'vendor_submissions',
        ['vendor_submission_id'],
        ['id'],
        ondelete='CASCADE'
    )


def downgrade() -> None:
    """Revert schema changes."""

    # Drop the named foreign keys first.

    op.drop_constraint(
        'fk_documents_vendor_submission_id',
        'documents',
        type_='foreignkey'
    )

    op.drop_constraint(
        'fk_documents_procurement_id',
        'documents',
        type_='foreignkey'
    )

    op.drop_index(
        'ix_document_submission',
        table_name='documents'
    )

    op.drop_index(
        'ix_document_procurement',
        table_name='documents'
    )

    op.alter_column(
        'documents',
        'uploaded_at',
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(),
        existing_nullable=False
    )

    op.drop_column('documents', 'extracted_text')
    op.drop_column('documents', 'vendor_submission_id')
    op.drop_column('documents', 'procurement_id')

    op.drop_index(
        'ix_req_eval_requirement',
        table_name='requirement_evaluations'
    )

    op.drop_index(
        'ix_req_eval_evaluation',
        table_name='requirement_evaluations'
    )

    op.drop_table('requirement_evaluations')

    op.drop_index(
        'ix_report_procurement',
        table_name='reports'
    )

    op.drop_table('reports')

    op.drop_index(
        'ix_processing_status',
        table_name='document_processing_jobs'
    )

    op.drop_index(
        'ix_processing_document',
        table_name='document_processing_jobs'
    )

    op.drop_table('document_processing_jobs')

    op.drop_index(
        'ix_chunk_document',
        table_name='document_chunks'
    )

    op.drop_table('document_chunks')

    op.drop_index(
        'ix_response_submission',
        table_name='vendor_requirement_responses'
    )

    op.drop_index(
        'ix_response_requirement',
        table_name='vendor_requirement_responses'
    )

    op.drop_table('vendor_requirement_responses')

    op.drop_table('procurement_evaluations')

    op.drop_index(
        op.f('ix_vendor_submissions_id'),
        table_name='vendor_submissions'
    )

    op.drop_index(
        'ix_submission_vendor',
        table_name='vendor_submissions'
    )

    op.drop_index(
        'ix_submission_procurement',
        table_name='vendor_submissions'
    )

    op.drop_table('vendor_submissions')

    op.drop_table('vendor_contacts')

    op.drop_index(
        'ix_requirement_procurement',
        table_name='procurement_requirements'
    )

    op.drop_index(
        op.f('ix_procurement_requirements_id'),
        table_name='procurement_requirements'
    )

    op.drop_table('procurement_requirements')

    op.drop_index(
        op.f('ix_vendors_id'),
        table_name='vendors'
    )

    op.drop_table('vendors')

    op.drop_index(
        op.f('ix_procurements_id'),
        table_name='procurements'
    )

    op.drop_table('procurements')
