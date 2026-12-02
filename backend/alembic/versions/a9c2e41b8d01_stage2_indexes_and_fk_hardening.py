"""stage2_indexes_and_fk_hardening

Revision ID: a9c2e41b8d01
Revises: f4eae19b927c
Create Date: 2026-12-02 16:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9c2e41b8d01'
down_revision: Union[str, Sequence[str], None] = 'f4eae19b927c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create composite query-performance indexes idempotently."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if 'stories' in tables:
        story_indexes = {i['name'] for i in inspector.get_indexes('stories')}
        if 'ix_stories_fam_status_mod' not in story_indexes:
            op.create_index(
                'ix_stories_fam_status_mod',
                'stories',
                ['family_id', 'status', 'moderation_status'],
                unique=False,
            )

    if 'family_members' in tables:
        fm_indexes = {i['name'] for i in inspector.get_indexes('family_members')}
        if 'ix_family_members_fam_status' not in fm_indexes:
            op.create_index(
                'ix_family_members_fam_status',
                'family_members',
                ['family_id', 'status'],
                unique=False,
            )

    if 'notifications' in tables:
        n_indexes = {i['name'] for i in inspector.get_indexes('notifications')}
        if 'ix_notifications_user_read_created' not in n_indexes:
            op.create_index(
                'ix_notifications_user_read_created',
                'notifications',
                ['user_id', 'read_status', 'created_at'],
                unique=False,
            )


def downgrade() -> None:
    """Drop Stage 2 composite indexes."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if 'notifications' in tables:
        n_indexes = {i['name'] for i in inspector.get_indexes('notifications')}
        if 'ix_notifications_user_read_created' in n_indexes:
            op.drop_index('ix_notifications_user_read_created', table_name='notifications')

    if 'family_members' in tables:
        fm_indexes = {i['name'] for i in inspector.get_indexes('family_members')}
        if 'ix_family_members_fam_status' in fm_indexes:
            op.drop_index('ix_family_members_fam_status', table_name='family_members')

    if 'stories' in tables:
        story_indexes = {i['name'] for i in inspector.get_indexes('stories')}
        if 'ix_stories_fam_status_mod' in story_indexes:
            op.drop_index('ix_stories_fam_status_mod', table_name='stories')
