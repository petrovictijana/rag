"""store sednica datum/vreme and odluka datum as text

Revision ID: d5b8e3a1f6c2
Revises: c7a1e2f4b8d9
Create Date: 2026-12-19 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd5b8e3a1f6c2'
down_revision: Union[str, Sequence[str], None] = 'c7a1e2f4b8d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'dnevni_red', 'datum_sednice',
        existing_type=sa.Date(),
        type_=sa.String(length=32),
        existing_nullable=True,
        postgresql_using="to_char(datum_sednice, 'DD.MM.YYYY')",
    )
    op.alter_column(
        'dnevni_red', 'vreme_sednice',
        existing_type=sa.Time(),
        type_=sa.String(length=16),
        existing_nullable=True,
        postgresql_using="to_char(vreme_sednice, 'HH24:MI')",
    )
    op.alter_column(
        'odluke', 'datum',
        existing_type=sa.Date(),
        type_=sa.String(length=32),
        existing_nullable=True,
        postgresql_using="to_char(datum, 'DD.MM.YYYY')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'odluke', 'datum',
        existing_type=sa.String(length=32),
        type_=sa.Date(),
        existing_nullable=True,
        postgresql_using="to_date(datum, 'DD.MM.YYYY')",
    )
    op.alter_column(
        'dnevni_red', 'vreme_sednice',
        existing_type=sa.String(length=16),
        type_=sa.Time(),
        existing_nullable=True,
        postgresql_using="to_timestamp(vreme_sednice, 'HH24:MI')::time",
    )
    op.alter_column(
        'dnevni_red', 'datum_sednice',
        existing_type=sa.String(length=32),
        type_=sa.Date(),
        existing_nullable=True,
        postgresql_using="to_date(datum_sednice, 'DD.MM.YYYY')",
    )
