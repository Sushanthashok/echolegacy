"""add_phase3_timeline_tree_comments_reports

Revision ID: f4eae19b927c
Revises: 15a5d2b05e30
Create Date: 2026-12-02 13:54:10.321280

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f4eae19b927c'
down_revision: Union[str, Sequence[str], None] = '15a5d2b05e30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    story_cols = {c['name'] for c in inspector.get_columns('stories')}
    if 'life_stage' not in story_cols:
        op.add_column('stories', sa.Column('life_stage', sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('stories', 'life_stage')
