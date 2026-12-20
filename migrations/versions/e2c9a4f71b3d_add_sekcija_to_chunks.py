"""add sekcija column to chunks

Revision ID: e2c9a4f71b3d
Revises: d5b8e3a1f6c2
Create Date: 2026-12-20 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e2c9a4f71b3d'
down_revision: Union[str, Sequence[str], None] = 'd5b8e3a1f6c2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('chunks', sa.Column('sekcija', sa.String(length=32), nullable=True))
    op.execute("UPDATE chunks SET sekcija = COALESCE(metadata->>'sekcija', 'tacka')")
    op.alter_column('chunks', 'sekcija', existing_type=sa.String(length=32), nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('chunks', 'sekcija')
