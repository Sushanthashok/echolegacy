"""Phase 3 Community API: Story Comments, Reporting, Chronological Family Timeline & Family Tree."""
import json
import re
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DBSession, joinedload, selectinload

from app.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.family import FamilyMember, FamilyRole, MembershipStatus
from app.models.governance import (
    Comment,
    FamilyMilestone,
    FamilyTreeNode,
    Notification,
    Report,
)
from app.models.story import ModerationStatus, Story, StoryStatus
from app.models.user import User, UserRole
from app.services import family_service, moderation_service, story_service

router = APIRouter(tags=["community"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateCommentRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class CreateReportRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)


class ResolveReportRequest(BaseModel):
    status: str = "resolved"  # resolved | dismissed
    moderate_action: Optional[str] = None  # optional: hide | trash


class CreateMilestoneRequest(BaseModel):
    year: int = Field(..., ge=1800, le=2100)
    title: str = Field(..., min_length=2, max_length=160)
    category: str = "Milestone"
    description: Optional[str] = Field(None, max_length=1000)


class TreeNodeRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    relationship_label: str = Field(..., min_length=1, max_length=80)
    generation_level: int = Field(0, ge=-5, le=5)
    birth_year: Optional[str] = Field(None, max_length=20)
    spouse_name: Optional[str] = Field(None, max_length=120)
    parent_node_id: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=1000)


def _require_member(db: DBSession, family_id: str, user: User):
    if user.role == UserRole.admin:
        return None
    m = family_service.get_active_membership(db, user.id, family_id)
    if not m:
        raise HTTPException(status_code=403, detail="You are not an active member of this family")
    return m


def _extract_year(timeline_year: Optional[str], created_at: Optional[datetime]) -> int:
    if timeline_year:
        match = re.search(r"(18\d{2}|19\d{2}|20\d{2})", timeline_year)
        if match:
            return int(match.group(1))
    return created_at.year if created_at else 2026


# ── Comments ──────────────────────────────────────────────────────────────────

@router.get("/stories/{story_id}/comments")
def list_comments(
    story_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")

    rows = (
        db.query(Comment)
        .options(joinedload(Comment.author))
        .filter(Comment.story_id == story_id)
        .order_by(Comment.created_at.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": c.id,
            "story_id": c.story_id,
            "user_id": c.user_id,
            "author_name": c.author.name if c.author else "Family Member",
            "content": c.content,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ]


@router.post("/stories/{story_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment(
    story_id: str,
    payload: CreateCommentRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    if not story.family_id:
        raise HTTPException(status_code=400, detail="Story is not assigned to a family")

    c = Comment(
        family_id=story.family_id,
        story_id=story.id,
        user_id=current_user.id,
        content=payload.content.strip(),
    )
    db.add(c)

    if story.storyteller_id != current_user.id:
        db.add(Notification(
            user_id=story.storyteller_id,
            family_id=story.family_id,
            story_id=story.id,
            message=f'{current_user.name} commented on your story "{story.title or "Untitled Memory"}".',
        ))

    db.commit()
    db.refresh(c)
    return {
        "id": c.id,
        "story_id": c.story_id,
        "user_id": c.user_id,
        "author_name": current_user.name,
        "content": c.content,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    c = db.query(Comment).filter(Comment.id == comment_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Comment not found")

    m = family_service.get_active_membership(db, current_user.id, c.family_id)
    is_mod = bool(m and m.role in (FamilyRole.admin, FamilyRole.moderator))
    if c.user_id != current_user.id and not is_mod and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Access denied")
    db.delete(c)
    db.commit()


# ── Reporting ─────────────────────────────────────────────────────────────────

@router.post("/stories/{story_id}/report", status_code=status.HTTP_201_CREATED)
def report_story(
    story_id: str,
    payload: CreateReportRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    story = story_service.get_story(db, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if not story_service.can_read_story(story, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    if not story.family_id:
        raise HTTPException(status_code=400, detail="Story has no family scope")

    rep = Report(
        family_id=story.family_id,
        story_id=story.id,
        reported_by=current_user.id,
        reason=payload.reason.strip(),
        status="open",
    )
    db.add(rep)

    # Notify Family Admins & Moderators
    mods = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.family_id == story.family_id,
            FamilyMember.status == MembershipStatus.active,
            FamilyMember.role.in_([FamilyRole.admin, FamilyRole.moderator]),
        )
        .all()
    )
    for m in mods:
        db.add(Notification(
            user_id=m.user_id,
            family_id=story.family_id,
            story_id=story.id,
            message=f'{current_user.name} reported "{story.title or "Untitled Memory"}": {payload.reason.strip()}',
        ))

    db.commit()
    db.refresh(rep)
    return {
        "id": rep.id,
        "story_id": rep.story_id,
        "status": rep.status,
        "reason": rep.reason,
        "created_at": rep.created_at.isoformat() if rep.created_at else None,
    }


@router.post("/reports/{report_id}/resolve")
def resolve_report(
    report_id: str,
    payload: ResolveReportRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")

    m = family_service.get_active_membership(db, current_user.id, rep.family_id)
    if current_user.role != UserRole.admin and (not m or m.role not in (FamilyRole.admin, FamilyRole.moderator)):
        raise HTTPException(status_code=403, detail="Family Administrator or Moderator required")

    if payload.status not in ("resolved", "dismissed"):
        raise HTTPException(status_code=400, detail="Invalid report status")

    rep.status = payload.status
    rep.resolved_by = current_user.id
    rep.resolved_at = datetime.utcnow()

    if payload.moderate_action in ("hide", "trash"):
        story = story_service.get_story(db, rep.story_id)
        if story:
            moderation_service.moderate_story(db, story, current_user, payload.moderate_action, rep.reason)

    db.commit()
    return {"id": rep.id, "status": rep.status}


# ── Chronological Family Timeline ─────────────────────────────────────────────

@router.get("/families/{family_id}/timeline")
def get_family_timeline(
    family_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Return chronological stories + custom milestones for a family (single membership check, eager loaded)."""
    caller_membership = _require_member(db, family_id, current_user)
    is_family_mod = current_user.role == UserRole.admin or bool(
        caller_membership and caller_membership.role in (FamilyRole.admin, FamilyRole.moderator)
    )

    items = []

    # 1. Milestones
    milestones = db.query(FamilyMilestone).filter(FamilyMilestone.family_id == family_id).all()
    for ms in milestones:
        items.append({
            "id": ms.id,
            "type": "milestone",
            "year": ms.year,
            "year_label": str(ms.year),
            "title": ms.title,
            "category": ms.category,
            "description": ms.description,
            "story_id": None,
            "can_delete": ms.created_by == current_user.id or is_family_mod,
        })

    # 2. Readable active stories in this family
    stories = (
        db.query(Story)
        .options(selectinload(Story.allowed_users))
        .filter(
            Story.family_id == family_id,
            Story.status.in_([StoryStatus.completed, StoryStatus.published]),
            Story.moderation_status == ModerationStatus.active,
        )
        .all()
    )
    for s in stories:
        if not story_service.can_read_story(s, current_user, db, caller_membership=caller_membership):
            continue
        yr = _extract_year(s.timeline_year, s.created_at)
        items.append({
            "id": s.id,
            "type": "story",
            "year": yr,
            "year_label": s.timeline_year or str(yr),
            "title": s.title or "Untitled Memory",
            "category": s.life_stage or (json.loads(s.themes)[0] if s.themes and json.loads(s.themes) else "Life Story"),
            "description": s.summary or "",
            "story_id": s.id,
            "people": json.loads(s.people) if s.people else [],
            "places": json.loads(s.places) if s.places else [],
            "can_delete": False,
        })

    items.sort(key=lambda x: (x["year"], x["title"] or ""))
    return items[skip : skip + limit]


@router.post("/families/{family_id}/milestones", status_code=status.HTTP_201_CREATED)
def create_milestone(
    family_id: str,
    payload: CreateMilestoneRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    _require_member(db, family_id, current_user)
    ms = FamilyMilestone(
        family_id=family_id,
        created_by=current_user.id,
        year=payload.year,
        title=payload.title.strip(),
        category=payload.category.strip() or "Milestone",
        description=payload.description.strip() if payload.description else None,
    )
    db.add(ms)
    db.commit()
    db.refresh(ms)
    return {
        "id": ms.id,
        "type": "milestone",
        "year": ms.year,
        "year_label": str(ms.year),
        "title": ms.title,
        "category": ms.category,
        "description": ms.description,
    }


@router.delete("/families/{family_id}/milestones/{milestone_id}", status_code=204)
def delete_milestone(
    family_id: str,
    milestone_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    ms = db.query(FamilyMilestone).filter(FamilyMilestone.id == milestone_id, FamilyMilestone.family_id == family_id).first()
    if not ms:
        raise HTTPException(status_code=404, detail="Milestone not found")
    m = family_service.get_active_membership(db, current_user.id, family_id)
    is_mod = bool(m and m.role in (FamilyRole.admin, FamilyRole.moderator))
    if ms.created_by != current_user.id and not is_mod and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Access denied")
    db.delete(ms)
    db.commit()


# ── Interactive Family Tree ───────────────────────────────────────────────────

@router.get("/families/{family_id}/tree")
def get_family_tree(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    _require_member(db, family_id, current_user)
    nodes = (
        db.query(FamilyTreeNode)
        .filter(FamilyTreeNode.family_id == family_id)
        .order_by(FamilyTreeNode.generation_level.asc(), FamilyTreeNode.name.asc())
        .all()
    )
    return [
        {
            "id": n.id,
            "family_id": n.family_id,
            "name": n.name,
            "relationship_label": n.relationship_label,
            "generation_level": n.generation_level,
            "birth_year": n.birth_year,
            "spouse_name": n.spouse_name,
            "parent_node_id": n.parent_node_id,
            "bio": n.bio,
        }
        for n in nodes
    ]


@router.post("/families/{family_id}/tree", status_code=status.HTTP_201_CREATED)
def add_tree_node(
    family_id: str,
    payload: TreeNodeRequest,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    _require_member(db, family_id, current_user)
    node = FamilyTreeNode(
        family_id=family_id,
        created_by=current_user.id,
        name=payload.name.strip(),
        relationship_label=payload.relationship_label.strip(),
        generation_level=payload.generation_level,
        birth_year=payload.birth_year.strip() if payload.birth_year else None,
        spouse_name=payload.spouse_name.strip() if payload.spouse_name else None,
        parent_node_id=payload.parent_node_id or None,
        bio=payload.bio.strip() if payload.bio else None,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return {
        "id": node.id,
        "family_id": node.family_id,
        "name": node.name,
        "relationship_label": node.relationship_label,
        "generation_level": node.generation_level,
        "birth_year": node.birth_year,
        "spouse_name": node.spouse_name,
        "parent_node_id": node.parent_node_id,
        "bio": node.bio,
    }


@router.delete("/families/{family_id}/tree/{node_id}", status_code=204)
def delete_tree_node(
    family_id: str,
    node_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    node = db.query(FamilyTreeNode).filter(FamilyTreeNode.id == node_id, FamilyTreeNode.family_id == family_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Family tree member not found")
    m = family_service.get_active_membership(db, current_user.id, family_id)
    is_mod = bool(m and m.role in (FamilyRole.admin, FamilyRole.moderator))
    if node.created_by != current_user.id and not is_mod and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Access denied")
    db.delete(node)
    db.commit()


@router.post("/families/{family_id}/tree/import")
def import_tree_from_family_and_stories(
    family_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Auto-populate family tree nodes from active members and AI-tagged story people."""
    _require_member(db, family_id, current_user)
    existing_names = {
        n.name.lower()
        for n in db.query(FamilyTreeNode).filter(FamilyTreeNode.family_id == family_id).all()
    }
    added = 0

    # 1. From Family Members
    members = (
        db.query(FamilyMember)
        .filter(FamilyMember.family_id == family_id, FamilyMember.status == MembershipStatus.active)
        .all()
    )
    for m in members:
        if m.user and m.user.name.lower() not in existing_names:
            gen = -1 if m.role == FamilyRole.admin else 0
            db.add(FamilyTreeNode(
                family_id=family_id,
                created_by=current_user.id,
                name=m.user.name,
                relationship_label="Family Admin" if m.role == FamilyRole.admin else "Family Member",
                generation_level=gen,
            ))
            existing_names.add(m.user.name.lower())
            added += 1

    # 2. From readable stories' AI people tags
    stories = (
        db.query(Story)
        .filter(Story.family_id == family_id, Story.moderation_status == ModerationStatus.active)
        .all()
    )
    for s in stories:
        if not s.people or not story_service.can_read_story(s, current_user, db):
            continue
        try:
            people_list = json.loads(s.people)
        except Exception:
            people_list = []
        for p in people_list:
            pname = str(p.get("name", "")).strip()
            prel = str(p.get("relationship", "Relative")).strip() or "Relative"
            if pname and pname.lower() not in existing_names:
                lower_rel = prel.lower()
                gen = -2 if "grand" in lower_rel else (-1 if any(k in lower_rel for k in ("mother", "father", "parent", "uncle", "aunt")) else (1 if any(k in lower_rel for k in ("child", "son", "daughter")) else 0))
                db.add(FamilyTreeNode(
                    family_id=family_id,
                    created_by=current_user.id,
                    name=pname,
                    relationship_label=prel,
                    generation_level=gen,
                ))
                existing_names.add(pname.lower())
                added += 1

    db.commit()
    return {"added_count": added}
