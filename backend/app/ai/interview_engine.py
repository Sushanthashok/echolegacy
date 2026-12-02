"""
Interview Engine — generates context-aware follow-up questions.

Design principles (from spec):
- Open-ended, one question at a time
- Gentle, warm tone — never intrusive or leading
- Refer to details from the last answer
- Detect and skip sensitive topics on decline
- Uses starter question bank organized by life stage
"""
import random
import re
from typing import Optional

from app.ai.llm_provider import LLMProvider

# ── Starter Question Bank ─────────────────────────────────────────────────────

STARTER_QUESTIONS: dict[str, list[str]] = {
    "childhood": [
        "Please share a story or memory from your childhood that you would like to preserve today. What happened?",
        "What is a vivid childhood story that still stands out in your mind today?",
        "What was your childhood home or neighborhood like, and what story comes to mind about it?",
        "Who is someone from your childhood you remember vividly, and what story comes to mind about them?",
        "What was school like for you growing up — is there a particular day or incident you remember?",
    ],
    "family": [
        "Please share a story about your family, parents, or heritage that you would like to preserve today. What happened?",
        "Tell me about your parents — what were they like as people?",
        "What traditions did your family have that you remember fondly?",
        "Who in your family had the biggest influence on who you became?",
        "Were there family stories or sayings that were passed down to you?",
    ],
    "work": [
        "Please share a story from your career or working life that you would like to preserve today. What happened?",
        "What was your very first job, and what story do you remember most from it?",
        "What kind of work have you found most meaningful in your life?",
        "Was there a moment in your career that you're especially proud of?",
        "What skills or crafts have you developed over the years that brought you pride?",
    ],
    "migration": [
        "Please share a story about traveling, moving, or starting fresh in a new place. What happened?",
        "If you moved or traveled to a new place, what was that experience like?",
        "What was hardest about adapting to a new place or new circumstances?",
        "How did your sense of home change over your life as you moved?",
        "Were there people who helped you settle into a new chapter of your life?",
    ],
    "traditions": [
        "Please share a story about a family celebration, festival, or tradition that you would like to preserve. What happened?",
        "What celebrations or rituals were most important to your family growing up?",
        "Are there recipes, songs, or customs you hope to pass on to future generations?",
        "How have traditions in your family changed across generations?",
        "Is there a tradition you'd love to see continue long after you're gone?",
    ],
    "lessons": [
        "Please share a pivotal life story and the lesson it taught you. What happened?",
        "What piece of wisdom took you the longest to truly understand?",
        "What would you tell your younger self if you could go back in time?",
        "What has life taught you about love, friendship, and family?",
        "What gives you the most joy and gratitude in this season of your life?",
    ],
}

DECLINE_SIGNALS = [
    "i don't want to", "i'd rather not", "skip", "next question",
    "that's private", "not comfortable", "move on", "prefer not",
    "don't want to talk about", "that's personal",
]

SYSTEM_PROMPT = """You are a warm, compassionate oral history interviewer helping an individual record and preserve their personal life story.

The storyteller starts by sharing their story in their own words. Your role is to ask deep, relevant follow-up questions directly connected to the events, people, places, and emotions mentioned in their story.

Key rules:
1. Ask exactly ONE single question at a time.
2. Directly reference specific words, people, feelings, or details the storyteller just mentioned in their response.
3. NEVER repeat a question that was already asked in the conversation history.
4. Move sequentially through the narrative:
   - Early follow-ups: Clarify who was there with them and the exact setting/time.
   - Middle follow-ups: Explore feelings, actions, dialogue, turning points, and reactions of others.
   - Later follow-ups: Explore lessons learned, family meaning, and reflections looking back.
5. Keep the tone warm, curious, and respectful."""


def _detected_decline(text: str) -> bool:
    lower = text.lower()
    return any(signal in lower for signal in DECLINE_SIGNALS)


class InterviewEngine:
    def __init__(self, provider: LLMProvider):
        self._provider = provider

    def get_starter_question(self, life_stage: Optional[str] = None) -> str:
        """Return the opening story prompt for the session."""
        if life_stage and life_stage in STARTER_QUESTIONS:
            return STARTER_QUESTIONS[life_stage][0]
        return "Please share your story or memory. Tell us what happened in your own words?"

    async def next_question(
        self,
        session_history: list[dict],  # [{"role": "assistant"|"user", "content": str}]
        last_answer: str,
        life_stage: Optional[str] = None,
    ) -> str:
        """Generate a context-aware follow-up question."""

        # If the person declined, pivot to a different topic
        if _detected_decline(last_answer):
            # Pick a question from a different stage
            all_stages = list(STARTER_QUESTIONS.keys())
            if life_stage and life_stage in all_stages:
                all_stages.remove(life_stage)
            pivot_stage = random.choice(all_stages) if all_stages else None
            return self.get_starter_question(pivot_stage)

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(session_history)
        messages.append({"role": "user", "content": last_answer})

        question = await self._provider.complete(messages, temperature=0.75)
        # Strip any markdown or extra whitespace
        question = re.sub(r"^\s*[-*•]\s*", "", question).strip()
        if not question.endswith("?"):
            question = question + "?"
        return question
