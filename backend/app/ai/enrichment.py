"""
Story enrichment via LLM — strict JSON output with Pydantic validation and retry.
"""
import json
import logging
from typing import Optional

from pydantic import BaseModel, ValidationError

from app.ai.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

MAX_RETRIES = 3

ENRICHMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "A short, evocative title for this story (max 10 words)"},
        "summary": {"type": "string", "description": "A 2–3 sentence summary of what the story covers"},
        "keywords": {"type": "array", "items": {"type": "string"}, "description": "5–10 keywords"},
        "themes": {"type": "array", "items": {"type": "string"}, "description": "2–5 broad life themes (e.g. 'Family & Heritage', 'Migration', 'Resilience')"},
        "people": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "relationship": {"type": "string"},
                },
                "required": ["name", "relationship"],
            },
            "description": "Named people mentioned in the story",
        },
        "places": {"type": "array", "items": {"type": "string"}, "description": "Places mentioned"},
        "timeline": {
            "type": "object",
            "properties": {
                "year_or_decade": {"type": "string"},
                "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
            },
            "required": ["year_or_decade", "confidence"],
        },
    },
    "required": ["title", "summary", "keywords", "themes", "people", "places", "timeline"],
}


ENRICHMENT_SYSTEM = """You are an archivist helping to catalogue an oral history recording.
Given a transcript of someone sharing a personal story, extract structured metadata.
Respond ONLY with a valid JSON object — no markdown, no commentary, no code fences.
Be faithful to what was actually said; do not infer information not present in the text."""


# ── Pydantic output schema ────────────────────────────────────────────────────

class PersonTag(BaseModel):
    name: str
    relationship: str


class TimelineTag(BaseModel):
    year_or_decade: str
    confidence: str


class EnrichmentResult(BaseModel):
    title: str
    summary: str
    keywords: list[str]
    themes: list[str]
    people: list[PersonTag]
    places: list[str]
    timeline: TimelineTag


# ── Main function ──────────────────────────────────────────────────────────────

async def enrich_story(transcript: str, provider: LLMProvider) -> Optional[EnrichmentResult]:
    """
    Call the LLM to enrich a transcript. Retries up to MAX_RETRIES times.
    Returns None if all attempts fail (caller should flag for manual review).
    """
    messages = [
        {"role": "system", "content": ENRICHMENT_SYSTEM},
        {"role": "user", "content": f"Transcript:\n\n{transcript}"},
    ]

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            raw = await provider.complete(messages, json_schema=ENRICHMENT_SCHEMA, temperature=0.3)

            # Strip markdown code fences if the model added them despite instructions
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip("` \n")

            data = json.loads(raw)
            result = EnrichmentResult(**data)
            return result

        except (json.JSONDecodeError, ValidationError, Exception) as exc:
            logger.warning("Enrichment attempt %d/%d failed: %s", attempt, MAX_RETRIES, exc)
            if attempt < MAX_RETRIES:
                messages.append({
                    "role": "user",
                    "content": (
                        f"The previous response was invalid. Error: {exc}. "
                        "Please respond with ONLY a valid JSON object matching the schema."
                    ),
                })

    logger.error("All enrichment retries exhausted for transcript of length %d", len(transcript))
    return None
