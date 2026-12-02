"""Tests for AI module: interview engine and enrichment parsing."""
import asyncio
import json
import pytest

from app.ai.mock_provider import MockLLMProvider
from app.ai.interview_engine import InterviewEngine, STARTER_QUESTIONS, _detected_decline
from app.ai.enrichment import enrich_story


# ── InterviewEngine ───────────────────────────────────────────────────────────

def test_starter_question_bank_completeness():
    """Verify all 6 life stages have questions."""
    expected_stages = {"childhood", "family", "work", "migration", "traditions", "lessons"}
    assert set(STARTER_QUESTIONS.keys()) == expected_stages
    for stage, questions in STARTER_QUESTIONS.items():
        assert len(questions) >= 5, f"Stage '{stage}' needs at least 5 questions"


def test_get_starter_question_valid_stage():
    engine = InterviewEngine(MockLLMProvider())
    q = engine.get_starter_question("childhood")
    assert q.strip()
    assert "?" in q


def test_get_starter_question_unknown_stage():
    engine = InterviewEngine(MockLLMProvider())
    q = engine.get_starter_question("unknown_stage")
    assert q.strip()


def test_decline_detection():
    assert _detected_decline("I don't want to talk about that")
    assert _detected_decline("Skip, please")
    assert _detected_decline("I'd rather not discuss that")
    assert not _detected_decline("I grew up in a small town")


def test_next_question_on_decline():
    engine = InterviewEngine(MockLLMProvider())
    q = asyncio.run(engine.next_question([], "Skip, please", "childhood"))
    assert q.strip()
    assert "?" in q


def test_next_question_normal():
    engine = InterviewEngine(MockLLMProvider())
    history = [{"role": "assistant", "content": "What is your earliest memory?"}]
    q = asyncio.run(engine.next_question(history, "I remember playing in the garden with my dog.", "childhood"))
    assert q.strip()
    assert "?" in q


# ── Enrichment ────────────────────────────────────────────────────────────────

def test_enrich_story_returns_valid_schema():
    provider = MockLLMProvider()
    transcript = "I grew up in a small village in Kerala. My mother used to tell stories every night."
    result = asyncio.run(enrich_story(transcript, provider))
    assert result is not None
    assert result.title
    assert result.summary
    assert isinstance(result.keywords, list)
    assert isinstance(result.themes, list)
    assert isinstance(result.people, list)
    assert isinstance(result.places, list)
    assert result.timeline.year_or_decade
    assert result.timeline.confidence in ("high", "medium", "low")


def test_enrich_story_people_have_name_and_relationship():
    provider = MockLLMProvider()
    result = asyncio.run(enrich_story("Test transcript", provider))
    assert result is not None
    for person in result.people:
        assert person.name
        assert person.relationship
