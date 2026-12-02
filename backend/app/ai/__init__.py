"""AI module factory — returns the configured LLM provider."""
from functools import lru_cache

from app.ai.llm_provider import LLMProvider
from app.config import get_settings


@lru_cache()
def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        from app.ai.gemini_provider import GeminiProvider
        return GeminiProvider()
    # Default: mock (safe for offline / CI)
    from app.ai.mock_provider import MockLLMProvider
    return MockLLMProvider()
