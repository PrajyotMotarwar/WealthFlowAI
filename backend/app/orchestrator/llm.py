from __future__ import annotations

import logging
from typing import Any, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def get_llm(provider: Optional[str] = None, temperature: float = 0.2) -> Any:
    """
    Return a LangChain chat model for either Gemini ('gemini') or local Ollama ('ollama').
    Defaults to settings.LLM_PROVIDER.
    """
    settings = get_settings()
    chosen = (provider or settings.LLM_PROVIDER).lower().strip()

    if chosen == "gemini":
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=temperature,
        )

    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=settings.OLLAMA_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
        temperature=temperature,
    )
