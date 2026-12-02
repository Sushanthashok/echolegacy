"""
Moderation & notification service for Phase 2 content governance and recoverable trash.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session as DBSession

from app.models.family import FamilyMember, FamilyRole, MembershipStatus
from app.models.governance import ModerationLog, Notification
from app.models.story import ModerationStatus, Story
from app.models.user import User, UserRole
from app.services import family_service


def _notify_user(db: DBSession, user_id: str, family_id: Optional[str], story_id: Optional[str], message: str) -> None:
    db.add(Notification(
        user_id=user_id,
        family_id=family_id,
        story_id=story_id,
        message=message,
    ))


def _notify_family_moderators(db: DBSession, family_id: str, story_id: str, message: str, exclude_user_id: Optional[str] = None) -> None:
    mods = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.family_id == family_id,
            FamilyMember.status == MembershipStatus.active,
            FamilyMember.role.in_([FamilyRole.admin, FamilyRole.moderator]),
        )
        .all()
    )
    for m in mods:
        if exclude_user_id and m.user_id == exclude_user_id:
            continue
        _notify_user(db, m.user_id, family_id, story_id, message)


def moderate_story(
    db: DBSession,
    story: Story,
    actor: User,
    action: str,
    reason: Optional[str] = None,
) -> Story:
    """Execute hide, trash, restore, or request_review with full audit trail & notifications."""
    action = action.lower().strip()
    if action not in ("hide", "trash", "restore", "request_review"):
        raise ValueError("Invalid moderation action")

    membership = family_service.get_active_membership(db, actor.id, story.family_id) if story.family_id else None
    is_family_admin = bool(membership and membership.role == FamilyRole.admin) or actor.role == UserRole.admin
    is_family_mod = bool(membership and membership.role in (FamilyRole.admin, FamilyRole.moderator)) or actor.role == UserRole.admin
    is_author = story.storyteller_id == actor.id

    story_label = story.title or "Untitled Memory"

    if action == "hide":
        if not is_family_mod:
            raise PermissionError("Only Family Administrators or Moderators can hide stories")
        story.moderation_status = ModerationStatus.hidden
        story.moderation_reason = reason or "Hidden by family moderator for review"
        story.moderated_by = actor.id
        story.moderated_at = datetime.utcnow()
        if not is_author:
            _notify_user(
                db, story.storyteller_id, story.family_id, story.id,
                f'Your story "{story_label}" was hidden by {actor.name}. Reason: {story.moderation_reason}'
            )

    elif action == "trash":
        if not (is_author or is_family_mod):
            raise PermissionError("You do not have permission to move this story to trash")
        story.moderation_status = ModerationStatus.trashed
        story.deleted_at = datetime.utcnow()
        story.moderation_reason = reason or ("Moved to trash by author" if is_author else "Moved to trash by family moderator")
        story.moderated_by = actor.id
        story.moderated_at = datetime.utcnow()
        if not is_author:
            _notify_user(
                db, story.storyteller_id, story.family_id, story.id,
                f'Your story "{story_label}" was moved to recoverable trash by {actor.name}. Reason: {story.moderation_reason}'
            )

    elif action == "restore":
        if story.moderation_status == ModerationStatus.trashed and not (is_family_admin or is_author):
            raise PermissionError("Only a Family Administrator or the author can restore trashed stories")
        if story.moderation_status in (ModerationStatus.hidden, ModerationStatus.review_requested) and not is_family_mod:
            raise PermissionError("Only Family Administrators or Moderators can restore hidden stories")
        story.moderation_status = ModerationStatus.active
        story.deleted_at = None
        story.moderation_reason = None
        story.moderated_by = actor.id
        story.moderated_at = datetime.utcnow()
        if not is_author:
            _notify_user(
                db, story.storyteller_id, story.family_id, story.id,
                f'Your story "{story_label}" has been restored and is visible again.'
            )

    elif action == "request_review":
        if not is_author:
            raise PermissionError("Only the story author can request a moderation review")
        if story.moderation_status not in (ModerationStatus.hidden, ModerationStatus.trashed):
            raise ValueError("Review can only be requested for hidden or trashed stories")
        story.moderation_status = ModerationStatus.review_requested
        if reason:
            story.moderation_reason = f"{story.moderation_reason or ''} | Author note: {reason}".strip(" |")
        if story.family_id:
            _notify_family_moderators(
                db, story.family_id, story.id,
                f'{actor.name} requested a review for "{story_label}".',
                exclude_user_id=actor.id,
            )

    if story.family_id:
        db.add(ModerationLog(
            family_id=story.family_id,
            story_id=story.id,
            story_title=story_label,
            action=action,
            action_by=actor.id,
            reason=reason,
        ))

    db.commit()
    db.refresh(story)
    return story
