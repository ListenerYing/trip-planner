"""LLM service module backed by LangChain chat models."""

import os
from typing import Optional

from langchain_openai import ChatOpenAI

from ..config import get_settings

_chat_model_instance = None


def get_chat_model() -> Optional[ChatOpenAI]:
    """Return a singleton LangChain chat model instance."""
    global _chat_model_instance

    if _chat_model_instance is None:
        settings = get_settings()
        api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or settings.openai_api_key
        base_url = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or settings.openai_base_url
        model = os.getenv("LLM_MODEL_ID") or os.getenv("OPENAI_MODEL") or settings.openai_model

        if not api_key:
            return None

        _chat_model_instance = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=model,
            temperature=0.2,
        )

    return _chat_model_instance


def reset_llm():
    """Reset the cached chat model."""
    global _chat_model_instance
    _chat_model_instance = None
