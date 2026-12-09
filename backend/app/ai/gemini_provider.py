"""
Google Gemini LLM provider.
Requires GEMINI_API_KEY in environment.
"""
import json
import logging
from typing import AsyncIterator, Optional

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

import google.generativeai as genai
from starlette.concurrency import run_in_threadpool

from app.ai.llm_provider import LLMProvider
from app.config import get_settings

logger = logging.getLogger(__name__)

FALLBACK_MODELS = ["gemini-3.1-flash-lite", "gemini-flash-latest", "gemini-3.5-flash"]


def _build_gemini_messages(messages: list[dict]) -> list[dict]:
    """Convert OpenAI-style message list to Gemini format."""
    result = []
    for m in messages:
        role = "model" if m["role"] == "assistant" else "user"
        result.append({"role": role, "parts": [m["content"]]})
    return result


class GeminiProvider(LLMProvider):
    def __init__(self):
        settings = get_settings()
        self._model_name = settings.gemini_model or "gemini-3.1-flash-lite"
        try:
            genai.configure(api_key=settings.gemini_api_key, transport="rest")
            self._model = genai.GenerativeModel(self._model_name)
        except Exception as e:
            logger.error("Failed to initialize Gemini model: %s", e)
            self._model = None

    async def complete(
        self,
        messages: list[dict],
        json_schema: Optional[dict] = None,
        temperature: float = 0.7,
    ) -> str:
        # Build a single prompt from the message list
        prompt_parts = []
        for m in messages:
            role_label = "Assistant" if m["role"] in ("assistant", "model") else "User"
            if m["role"] == "system":
                role_label = "System"
            prompt_parts.append(f"{role_label}: {m['content']}")
        full_prompt = "\n\n".join(prompt_parts)

        if json_schema:
            full_prompt += (
                f"\n\nRespond ONLY with valid JSON matching this schema:\n"
                f"{json.dumps(json_schema, indent=2)}\n"
                "Do not include markdown fences or any text outside the JSON object."
            )

        candidate_models = [self._model_name] + [m for m in FALLBACK_MODELS if m != self._model_name]
        for candidate in candidate_models:
            try:
                model = genai.GenerativeModel(candidate)
                response = await run_in_threadpool(
                    model.generate_content,
                    full_prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=temperature,
                        max_output_tokens=1024,
                    ),
                    request_options={"timeout": 12},
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                err_str = str(e).lower()
                logger.warning("Gemini candidate %s failed: %s", candidate, e)
                # Abort retry loop immediately on auth/key errors instead of burning extra timeouts
                if "api_key_invalid" in err_str or "api key not valid" in err_str or "401" in err_str or "403" in err_str:
                    break
                continue

        logger.warning("All Gemini candidate models failed. Falling back to smart offline interview engine.")
        from app.ai.mock_provider import MockLLMProvider
        return await MockLLMProvider().complete(messages, json_schema=json_schema, temperature=temperature)

    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        prompt_parts = [f"{m['role'].capitalize()}: {m['content']}" for m in messages]
        full_prompt = "\n\n".join(prompt_parts)

        response = self._model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(temperature=temperature),
            stream=True,
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text
