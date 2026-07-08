"""Cliente e erros para comunicação com provedores de LLM."""

from app.llm.client import (
    LLMError,
    LLMResponseFormatError,
    LLMUnavailableError,
    OpenAICompatibleLLMClient,
)

__all__ = [
    "LLMError",
    "LLMResponseFormatError",
    "LLMUnavailableError",
    "OpenAICompatibleLLMClient",
]
