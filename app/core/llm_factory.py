"""
LLM Factory — returns the right LangChain chat model based on environment.

  Development  →  Google Gemini  (free tier, fast iteration)
  Production   →  OpenAI GPT-4o  (higher quality, credit-based)

Usage
-----
    from app.core.llm_factory import get_chat_llm, get_structured_llm

    # For the agent executor (tool calling)
    llm = get_chat_llm(temperature=0.3)

    # For structured JSON generation (no tool loop)
    llm = get_structured_llm(temperature=0.2)

Rules
-----
- NEVER import ChatOpenAI or ChatGoogleGenerativeAI directly in business logic.
- Always go through this factory so the provider switch is automatic.
- json_mode=True enforces JSON output — use for plan/analysis generation.
"""

from langchain_core.language_models import BaseChatModel
from app.core.config import settings
from app.core.logger import logger


def get_chat_llm(temperature: float = 0.3) -> BaseChatModel:
    """
    Returns the chat LLM used by the agent executor.
    Supports tool calling (function calling API).
    """
    if settings.use_gemini:
        return _gemini_llm(settings.gemini_chat_model, temperature)
    return _openai_llm(settings.openai_chat_model, temperature)


def get_structured_llm(temperature: float = 0.2) -> BaseChatModel:
    """
    Returns the LLM for structured JSON generation.
    JSON mode is enforced — the model MUST return valid JSON.
    Use this for plan generation, analysis, and any fixed-schema output.
    """
    if settings.use_gemini:
        return _gemini_llm(settings.gemini_model, temperature, json_mode=True)
    return _openai_llm(settings.openai_model, temperature, json_mode=True)


# ─── Private builders ─────────────────────────────────────────────────────────

def _openai_llm(model: str, temperature: float, json_mode: bool = False) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    kwargs: dict = dict(
        model=model,
        temperature=temperature,
        api_key=settings.openai_api_key,
    )
    if json_mode:
        kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}

    logger.debug("Using OpenAI LLM", model=model, json_mode=json_mode)
    return ChatOpenAI(**kwargs)


def _gemini_llm(model: str, temperature: float, json_mode: bool = False) -> BaseChatModel:
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError as e:
        raise ImportError(
            "langchain-google-genai is required for Gemini support. "
            "Run: uv add langchain-google-genai"
        ) from e

    kwargs: dict = dict(
        model=model,
        temperature=temperature,
        google_api_key=settings.gemini_api_key,
        # Gemini doesn't support the system role natively — convert to human
        convert_system_message_to_human=True,
    )
    if json_mode:
        # Gemini JSON mode via response_mime_type
        kwargs["generation_config"] = {"response_mime_type": "application/json"}

    logger.debug("Using Gemini LLM", model=model, json_mode=json_mode)
    return ChatGoogleGenerativeAI(**kwargs)
