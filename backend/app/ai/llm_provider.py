"""Abstract LLM provider interface."""
from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional


class LLMProvider(ABC):
    """Provider-agnostic interface for LLM completion."""

    @abstractmethod
    async def complete(
        self,
        messages: list[dict],
        json_schema: Optional[dict] = None,
        temperature: float = 0.7,
    ) -> str:
        """Return a complete text response."""
        ...

    @abstractmethod
    async def stream(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        """Yield token chunks as they arrive."""
        ...
