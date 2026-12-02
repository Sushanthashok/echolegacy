"""Enrichment service — orchestrates LLM enrichment for a story."""
import logging

from sqlalchemy.orm import Session as DBSession

from app.ai import get_llm_provider
from app.ai.enrichment import enrich_story
from app.models.story import Story
from app.services import story_service

logger = logging.getLogger(__name__)


async def run_enrichment(db: DBSession, story: Story) -> Story:
    """
    Call AI enrichment on the story's full transcript and persist results.
    Returns the updated story. Logs a warning if enrichment fails.
    """
    transcript = story.full_transcript or ""
    if not transcript.strip() and story.segments:
        transcript = " ".join((s.edited_text or s.text) for s in sorted(story.segments, key=lambda s: s.segment_index))
        story.full_transcript = transcript
        db.commit()

    if not transcript.strip():
        logger.warning("Story %s has no transcript — skipping enrichment", story.id)
        return story

    provider = get_llm_provider()
    result = await enrich_story(transcript, provider)

    if result is None:
        logger.error("Enrichment failed for story %s", story.id)
        return story

    return story_service.apply_enrichment(db, story, result)
