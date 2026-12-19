"""drop unique on odluke document_id

Revision ID: b04d99ab2a45
Revises: a1f3c9d2b4e6
Create Date: 2026-12-19 11:36:04.060945

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b04d99ab2a45'
down_revision: Union[str, Sequence[str], None] = 'a1f3c9d2b4e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # jedan PDF sadrži više odluka -> document_id ne sme biti unique;
    # unique indeks zamenjujemo običnim indeksom na FK-u
    op.drop_constraint('odluke_document_id_key', 'odluke', type_='unique')
    op.create_index(op.f('ix_odluke_document_id'), 'odluke', ['document_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_odluke_document_id'), table_name='odluke')
    op.create_unique_constraint('odluke_document_id_key', 'odluke', ['document_id'])
