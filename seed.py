"""
EchoLegacy Seed Script
Creates a demo family (3 users, 3 stories with enrichment tags) in the database.
Run from the /backend directory: python ../seed.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

os.environ.setdefault("DATABASE_URL", "sqlite:///./backend/echolegacy.db")
os.environ.setdefault("LLM_PROVIDER", "mock")

from app.database import SessionLocal, create_tables, create_fts_tables, engine
from app.config import get_settings
import app.models  # noqa

settings = get_settings()

create_tables()
create_fts_tables(settings.database_url)

from app.services.auth_service import create_user, get_user_by_email
from app.models.user import UserRole
from app.models.story import Story, StorySegment, StoryPermission, StoryStatus

db = SessionLocal()


def seed():
    print("[*] Seeding EchoLegacy demo data...")

    # ── Users ──────────────────────────────────────────────────────────────────
    storyteller = get_user_by_email(db, "parvati@echolegacy.demo")
    if not storyteller:
        storyteller = create_user(db, "parvati@echolegacy.demo", "Parvati Nair",
                                   "demo1234", UserRole.storyteller)
        print(f"  [+] Storyteller: {storyteller.name} ({storyteller.email})")

    family1 = get_user_by_email(db, "arjun@echolegacy.demo")
    if not family1:
        family1 = create_user(db, "arjun@echolegacy.demo", "Arjun Nair",
                               "demo1234", UserRole.family_member)
        print(f"  [+] Family Member: {family1.name} ({family1.email})")

    admin_user = get_user_by_email(db, "admin@echolegacy.demo")
    if not admin_user:
        admin_user = create_user(db, "admin@echolegacy.demo", "Demo Admin",
                                  "admin1234", UserRole.admin)
        print(f"  [+] Admin: {admin_user.name} ({admin_user.email})")

    # ── Stories ────────────────────────────────────────────────────────────────
    existing = db.query(Story).filter(Story.storyteller_id == storyteller.id).count()
    if existing >= 3:
        print("  ℹ Stories already seeded — skipping")
        db.close()
        return

    stories_data = [
        {
            "title": "Monsoon Memories",
            "summary": (
                "Parvati shares vivid memories of growing up in rural Kerala, "
                "where the annual monsoon transformed the landscape and brought the whole village together. "
                "Her grandmother's storytelling during rainy evenings became a cherished ritual."
            ),
            "transcript": (
                "I grew up in a small village in Kerala. The monsoon rains were my favourite time of year. "
                "My grandmother would tell us stories about the old days, sitting on the veranda while the rain came down. "
                "She taught me how to cook rice pudding the traditional way. "
                "The smell of wet earth after the first rains — I can still feel it."
            ),
            "keywords": json.dumps(["monsoon", "Kerala", "grandmother", "childhood", "rain", "rice pudding"]),
            "themes": json.dumps(["Family & Heritage", "Childhood", "Nature"]),
            "people": json.dumps([{"name": "Grandmother", "relationship": "grandmother"}]),
            "places": json.dumps(["Kerala", "village veranda"]),
            "timeline_year": "1950s",
            "timeline_confidence": "medium",
            "permission": StoryPermission.all_family,
            "status": StoryStatus.published,
            "segments": [
                (0.0, 4.5, "I grew up in a small village in Kerala."),
                (4.5, 10.0, "The monsoon rains were my favourite time of year."),
                (10.0, 18.0, "My grandmother would tell us stories about the old days, sitting on the veranda while the rain came down."),
                (18.0, 24.5, "She taught me how to cook rice pudding the traditional way."),
                (24.5, 30.0, "The smell of wet earth after the first rains — I can still feel it."),
            ],
        },
        {
            "title": "The Printing Press",
            "summary": (
                "At sixteen, Parvati's husband took his first job at a small printing press in Calicut, "
                "working for the demanding but fair Mr. Menon. "
                "The lessons of discipline and craftsmanship learned there shaped his entire career."
            ),
            "transcript": (
                "My first job was at a small printing press in Calicut. I was sixteen years old. "
                "The owner, Mr. Menon, was very strict but fair. "
                "I learned more about hard work in that press than in all my years of school. "
                "We printed newspapers and wedding invitations. "
                "The smell of ink in the morning — that is what I remember most."
            ),
            "keywords": json.dumps(["printing press", "first job", "Calicut", "Mr. Menon", "hard work"]),
            "themes": json.dumps(["Work & Craft", "Coming of Age", "Mentorship"]),
            "people": json.dumps([{"name": "Mr. Menon", "relationship": "employer/mentor"}]),
            "places": json.dumps(["Calicut", "printing press"]),
            "timeline_year": "1960s",
            "timeline_confidence": "high",
            "permission": StoryPermission.all_family,
            "status": StoryStatus.published,
            "segments": [
                (0.0, 5.0, "My first job was at a small printing press in Calicut."),
                (5.0, 9.0, "I was sixteen years old."),
                (9.0, 15.0, "The owner, Mr. Menon, was very strict but fair."),
                (15.0, 24.0, "I learned more about hard work in that press than in all my years of school."),
                (24.0, 29.0, "We printed newspapers and wedding invitations."),
                (29.0, 35.0, "The smell of ink in the morning — that is what I remember most."),
            ],
        },
        {
            "title": "New City, Old Roots",
            "summary": (
                "Moving to Bombay in 1965 was a shock to the senses and the soul. "
                "Parvati describes the loneliness of the first months and how a tight-knit Malayali community "
                "preserved cultural identity far from home through shared festivals and food."
            ),
            "transcript": (
                "When I moved to Bombay in 1965, everything was different. The city never slept. "
                "I was homesick for the first few months. "
                "But I found a community of people from Kerala and that helped. "
                "We would celebrate Onam together and cook traditional food to remind us of home. "
                "Bombay taught me that you can carry your roots wherever you go."
            ),
            "keywords": json.dumps(["Bombay", "migration", "Onam", "Kerala community", "homesickness", "1965"]),
            "themes": json.dumps(["Migration & Identity", "Community", "Cultural Preservation"]),
            "people": json.dumps([{"name": "Malayali community", "relationship": "fellow migrants"}]),
            "places": json.dumps(["Bombay", "Kerala"]),
            "timeline_year": "1965",
            "timeline_confidence": "high",
            "permission": StoryPermission.all_family,
            "status": StoryStatus.published,
            "segments": [
                (0.0, 6.0, "When I moved to Bombay in 1965, everything was different."),
                (6.0, 9.0, "The city never slept."),
                (9.0, 15.0, "I was homesick for the first few months."),
                (15.0, 21.0, "But I found a community of people from Kerala and that helped."),
                (21.0, 30.0, "We would celebrate Onam together and cook traditional food to remind us of home."),
                (30.0, 37.0, "Bombay taught me that you can carry your roots wherever you go."),
            ],
        },
    ]

    for i, sdata in enumerate(stories_data, 1):
        segments = sdata.pop("segments")
        story = Story(
            storyteller_id=storyteller.id,
            full_transcript=sdata.pop("transcript"),
            enrichment_reviewed=True,
            **sdata,
        )
        db.add(story)
        db.flush()  # get the ID

        for idx, (start, end, text) in enumerate(segments):
            db.add(StorySegment(
                story_id=story.id,
                segment_index=idx,
                start_sec=start,
                end_sec=end,
                text=text,
            ))

        db.commit()
        print(f"  [+] Story {i}: '{story.title}' (id={story.id[:8]})")

    db.close()
    print("\n[OK] Seed complete!")
    print("\nDemo credentials:")
    print("  Storyteller:   parvati@echolegacy.demo  / demo1234")
    print("  Family Member: arjun@echolegacy.demo    / demo1234")
    print("  Admin:         admin@echolegacy.demo    / admin1234")


if __name__ == "__main__":
    seed()
