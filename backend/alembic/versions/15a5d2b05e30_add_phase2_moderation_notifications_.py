"""add_phase2_moderation_notifications_media

Revision ID: 15a5d2b05e30
Revises: 3ae9397c209c
Create Date: 2026-12-02 12:46:47.535677

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '15a5d2b05e30'
down_revision: Union[str, Sequence[str], None] = '3ae9397c209c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema safely whether tables were pre-created or not."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if 'media' not in tables:
        op.create_table(
            'media',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('family_id', sa.String(), nullable=False),
            sa.Column('story_id', sa.String(), nullable=True),
            sa.Column('uploaded_by', sa.String(), nullable=False),
            sa.Column('media_type', sa.Enum('photo', 'video', name='mediatype'), nullable=False),
            sa.Column('file_path', sa.String(), nullable=False),
            sa.Column('title', sa.String(), nullable=True),
            sa.Column('caption', sa.Text(), nullable=True),
            sa.Column('mime_type', sa.String(), nullable=False),
            sa.Column('file_size', sa.Integer(), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['family_id'], ['families.id']),
            sa.ForeignKeyConstraint(['story_id'], ['stories.id']),
            sa.ForeignKeyConstraint(['uploaded_by'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_media_family_id'), 'media', ['family_id'], unique=False)
        op.create_index(op.f('ix_media_story_id'), 'media', ['story_id'], unique=False)

    if 'moderation_logs' not in tables:
        op.create_table(
            'moderation_logs',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('family_id', sa.String(), nullable=False),
            sa.Column('story_id', sa.String(), nullable=True),
            sa.Column('story_title', sa.String(), nullable=True),
            sa.Column('action', sa.String(), nullable=False),
            sa.Column('action_by', sa.String(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=True),
            sa.Column('timestamp', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['action_by'], ['users.id']),
            sa.ForeignKeyConstraint(['family_id'], ['families.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_moderation_logs_family_id'), 'moderation_logs', ['family_id'], unique=False)
        op.create_index(op.f('ix_moderation_logs_story_id'), 'moderation_logs', ['story_id'], unique=False)

    if 'notifications' not in tables:
        op.create_table(
            'notifications',
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('user_id', sa.String(), nullable=False),
            sa.Column('family_id', sa.String(), nullable=True),
            sa.Column('story_id', sa.String(), nullable=True),
            sa.Column('message', sa.Text(), nullable=False),
            sa.Column('read_status', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['family_id'], ['families.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_notifications_family_id'), 'notifications', ['family_id'], unique=False)
        op.create_index(op.f('ix_notifications_user_id'), 'notifications', ['user_id'], unique=False)

    story_cols = {c['name'] for c in inspector.get_columns('stories')}
    if 'moderation_status' not in story_cols:
        mod_status_enum = sa.Enum('active', 'hidden', 'trashed', 'review_requested', name='moderationstatus')
        mod_status_enum.create(bind, checkfirst=True)
        op.add_column('stories', sa.Column('moderation_status', mod_status_enum, server_default='active', nullable=False))
    if 'moderation_reason' not in story_cols:
        op.add_column('stories', sa.Column('moderation_reason', sa.Text(), nullable=True))
    if 'moderated_by' not in story_cols:
        op.add_column('stories', sa.Column('moderated_by', sa.String(), nullable=True))
    if 'moderated_at' not in story_cols:
        op.add_column('stories', sa.Column('moderated_at', sa.DateTime(), nullable=True))
    if 'deleted_at' not in story_cols:
        op.add_column('stories', sa.Column('deleted_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('stories', 'deleted_at')
    op.drop_column('stories', 'moderated_at')
    op.drop_column('stories', 'moderated_by')
    op.drop_column('stories', 'moderation_reason')
    op.drop_column('stories', 'moderation_status')
    op.drop_index(op.f('ix_notifications_user_id'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_family_id'), table_name='notifications')
    op.drop_table('notifications')
    op.drop_index(op.f('ix_moderation_logs_story_id'), table_name='moderation_logs')
    op.drop_index(op.f('ix_moderation_logs_family_id'), table_name='moderation_logs')
    op.drop_table('moderation_logs')
    op.drop_index(op.f('ix_media_story_id'), table_name='media')
    op.drop_index(op.f('ix_media_family_id'), table_name='media')
    op.drop_table('media')
