"""
Mock LLM provider for offline testing.
Returns deterministic, plausible responses without calling any external service.
"""
import asyncio
import json
from typing import AsyncIterator, Optional

from app.ai.llm_provider import LLMProvider


TEN_FOLLOWUPS = [
    "Thank you for sharing that story. Who was there with you when this happened, and can you tell me more about them?",
    "Around what year or time in your life did this take place, and where were you?",
    "What do you remember seeing or hearing around you at that exact moment?",
    "How were you feeling during that experience, and how did the people around you react?",
    "Was there a specific turning point in this story that you remember most clearly?",
    "How did things turn out right after that incident happened?",
    "Did this experience change the way you thought about things or people back then?",
    "Were there any traditions, customs, or habits connected to what happened in this memory?",
    "Is there anyone from this story that you still think about often today?",
    "Looking back now, what is the most important lesson or feeling that stayed with you from this memory?",
]

MOCK_ENRICHMENT = {
    "title": "A Life Well Remembered",
    "summary": (
        "The storyteller shares warm memories of their childhood home, "
        "the values instilled by their parents, and pivotal moments that "
        "shaped their journey through life. The narrative weaves together "
        "family traditions with personal milestones."
    ),
    "keywords": ["childhood", "family", "traditions", "values", "memories"],
    "themes": ["Family & Heritage", "Resilience", "Community"],
    "people": [
        {"name": "Mother", "relationship": "parent"},
        {"name": "Father", "relationship": "parent"},
    ],
    "places": ["hometown", "family home"],
    "timeline": {"year_or_decade": "1950s–1960s", "confidence": "medium"},
}


class MockLLMProvider(LLMProvider):
    """Deterministic mock — no network calls, safe for CI and offline demos."""

    def __init__(self):
        self._question_index = 0

    async def complete(
        self,
        messages: list[dict],
        json_schema: Optional[dict] = None,
        temperature: float = 0.7,
    ) -> str:
        await asyncio.sleep(0.05)  # simulate latency
        last_user = next(
            (m["content"] for m in reversed(messages) if m.get("role") == "user"), ""
        )

        if json_schema:
            # Enrichment mode — return structured JSON
            return json.dumps(MOCK_ENRICHMENT)

        # Interview mode — progressive 10 unique non-repeating follow-up questions
        user_turns = [m for m in messages if m.get("role") == "user" and m.get("content")]
        turn_count = max(0, len(user_turns) - 1)  # 0-indexed after initial story

        if turn_count < len(TEN_FOLLOWUPS):
            return TEN_FOLLOWUPS[turn_count]

        # Beyond 10, conclude gracefully
        return "Thank you for sharing this complete journey with me. Is there any final thought or message you would like to leave for your family?"

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        response = await self.complete(messages, temperature=temperature)
        for word in response.split():
            await asyncio.sleep(0.01)
            yield word + " "
