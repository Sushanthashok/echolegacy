"""initial_schema — safely ensures base schema exists on fresh DBs before incremental revisions.

Revision ID: c587d305132d
Revises: 
Create Date: 2026-11-30 14:28:06.864140

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.database import Base
import app.models  # noqa: F401


# revision identifiers, used by Alembic.
revision: str = 'c587d305132d'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema cleanly on both fresh and pre-bootstrapped databases."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if 'users' not in existing_tables or 'stories' not in existing_tables:
        Base.metadata.create_all(bind=bind)

    story_indexes = {idx['name'] for idx in inspector.get_indexes('stories')}
    if 'ix_stories_family_id' not in story_indexes:
        op.create_index(op.f('ix_stories_family_id'), 'stories', ['family_id'], unique=False)

    user_indexes = {idx['name'] for idx in inspector.get_indexes('users')}
    if 'ix_users_family_id' not in user_indexes:
        op.create_index(op.f('ix_users_family_id'), 'users', ['family_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'users' in inspector.get_table_names():
        user_indexes = {idx['name'] for idx in inspector.get_indexes('users')}
        if 'ix_users_family_id' in user_indexes:
            op.drop_index(op.f('ix_users_family_id'), table_name='users')
    if 'stories' in inspector.get_table_names():
        story_indexes = {idx['name'] for idx in inspector.get_indexes('stories')}
        if 'ix_stories_family_id' in story_indexes:
            op.drop_index(op.f('ix_stories_family_id'), table_name='stories')
