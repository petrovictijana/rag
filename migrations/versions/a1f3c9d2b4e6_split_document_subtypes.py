"""split document subtypes (dnevni_red, odluke) and thin documents

Revision ID: a1f3c9d2b4e6
Revises: 3268c9335e35
Create Date: 2026-12-19 10:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import pgvector


# revision identifiers, used by Alembic.
revision: str = 'a1f3c9d2b4e6'
down_revision: Union[str, Sequence[str], None] = '3268c9335e35'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(op.f('ix_chunks_document_id'), table_name='chunks')
    op.drop_table('chunks')

    op.execute("TRUNCATE TABLE documents")

    op.add_column('documents', sa.Column('hash', sa.String(length=64), nullable=False))
    op.drop_column('documents', 'dan')
    op.drop_column('documents', 'datum_sednice')
    op.drop_column('documents', 'vreme_sednice')
    op.drop_column('documents', 'sala')
    op.drop_column('documents', 'institut')
    op.drop_column('documents', 'potpisnik')
    op.create_unique_constraint('uq_documents_document_name', 'documents', ['document_name'])
    op.create_unique_constraint('uq_documents_hash', 'documents', ['hash'])

    op.create_table(
        'dnevni_red',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('document_id', sa.UUID(), nullable=False),
        sa.Column('dan', sa.String(length=32), nullable=True),
        sa.Column('datum_sednice', sa.Date(), nullable=True),
        sa.Column('vreme_sednice', sa.Time(), nullable=True),
        sa.Column('sala', sa.String(length=64), nullable=True),
        sa.Column('institut', sa.String(length=255), nullable=True),
        sa.Column('potpisnik', sa.String(length=255), nullable=True),
        sa.Column('tacke', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id'),
    )

    op.create_table(
        'odluke',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('document_id', sa.UUID(), nullable=False),
        sa.Column('dnevni_red_id', sa.UUID(), nullable=True),
        sa.Column('broj', sa.String(length=64), nullable=True),
        sa.Column('datum', sa.Date(), nullable=True),
        sa.Column('potpisnik', sa.String(length=255), nullable=True),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['dnevni_red_id'], ['dnevni_red.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id'),
    )
    op.create_index(op.f('ix_odluke_dnevni_red_id'), 'odluke', ['dnevni_red_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_odluke_dnevni_red_id'), table_name='odluke')
    op.drop_table('odluke')
    op.drop_table('dnevni_red')

    op.drop_constraint('uq_documents_hash', 'documents', type_='unique')
    op.drop_constraint('uq_documents_document_name', 'documents', type_='unique')
    op.drop_column('documents', 'hash')
    op.add_column('documents', sa.Column('potpisnik', sa.String(length=255), nullable=True))
    op.add_column('documents', sa.Column('institut', sa.String(length=255), nullable=True))
    op.add_column('documents', sa.Column('sala', sa.String(length=64), nullable=True))
    op.add_column('documents', sa.Column('vreme_sednice', sa.Time(), nullable=True))
    op.add_column('documents', sa.Column('datum_sednice', sa.Date(), nullable=True))
    op.add_column('documents', sa.Column('dan', sa.String(length=32), nullable=True))

    op.create_table(
        'chunks',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('document_id', sa.UUID(), nullable=False),
        sa.Column('broj_tacke', sa.Integer(), nullable=True),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=1024), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_chunks_document_id'), 'chunks', ['document_id'], unique=False)
