"""
LLM Factory — task-specific model routing via OpenRouter.

All tasks use OpenRouter (OpenAI-API-compatible).
OPENROUTER_API_KEY is the only required API key.

  get_chat_llm()       → OPENROUTER_REASONING_MODEL  (chat agent, tool calling)
  get_plan_llm()       → OPENROUTER_GENERAL_MODEL    (structured JSON generation)
  get_reasoning_llm()  → OPENROUTER_REASONING_MODEL  (deep analysis, evaluation)
  get_vision_llm()     → OPENROUTER_REASONING_MODEL  (multimodal vision)

Why OpenRouter for the chat agent?
  create_openai_tools_agent requires OpenAI's function-calling format.
  Gemini uses a different tool format — the agent executor crashes.
  OpenRouter is OpenAI-API-compatible and works correctly.

Rules
-----
- NEVER import ChatOpenAI or ChatGoogleGenerativeAI directly in business logic.
- Always go through this factory so the provider switch is automatic.
- get_plan_llm() is for structured JSON — use for any fixed-schema output.
"""

from langchain_core.language_models import BaseChatModel
from app.core.config import settings
from app.core.logger import logger


# ─── Public task-specific factories ──────────────────────────────────────────

def get_chat_llm(temperature: float = 0.3, streaming: bool = False) -> BaseChatModel:
    """
    Chat agent — tool calling, conversational responses.
    Uses the reasoning model for deep context understanding + tool use.

    MUST use an OpenAI-compatible model because the agent executor uses
    create_openai_tools_agent which requires OpenAI function-calling format.
    """
    _require_openrouter()
    return _openrouter(settings.openrouter_reasoning_model, temperature, streaming=streaming)


def get_plan_llm(temperature: float = 0.2) -> BaseChatModel:
    """
    Structured JSON generation — plan creation, analysis, summarization.
    Uses the general model (GPT-4o class) for reliable structured output.
    """
    _require_openrouter()
    return _openrouter(settings.openrouter_general_model, temperature)


def get_reasoning_llm(temperature: float = 0.1) -> BaseChatModel:
    """
    Deep reasoning — evaluation, complex multi-step analysis.
    Uses the reasoning model explicitly.
    """
    _require_openrouter()
    return _openrouter(settings.openrouter_reasoning_model, temperature)


def get_vision_llm() -> BaseChatModel:
    """
    Vision — multimodal image analysis.
    Uses the reasoning model (must support vision inputs).
    Note: For direct multimodal calls, use the openai SDK with base_url set to
    OpenRouter instead of this LangChain wrapper.
    """
    _require_openrouter()
    return _openrouter(settings.openrouter_reasoning_model, temperature=0.1)


# Legacy alias — kept for backward compatibility
def get_structured_llm(temperature: float = 0.2) -> BaseChatModel:
    """Alias for get_plan_llm(). Use get_plan_llm() in new code."""
    return get_plan_llm(temperature)


# ─── Private helpers ──────────────────────────────────────────────────────────

def _require_openrouter() -> None:
    if not settings.has_openrouter:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "All LLM tasks require OpenRouter. "
            "Add OPENROUTER_API_KEY to your .env file."
        )


def _openrouter(model: str, temperature: float, streaming: bool = False) -> BaseChatModel:
    """
    OpenRouter via the OpenAI-compatible API.
    Uses ChatOpenAI with base_url pointing at OpenRouter.
    Sends required HTTP-Referer and X-Title headers.
    """
    from langchain_openai import ChatOpenAI

    logger.debug("LLM: OpenRouter", model=model, streaming=streaming)
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=settings.openrouter_api_key,
        base_url="https://openrouter.ai/api/v1",
        streaming=streaming,
        default_headers={
            "HTTP-Referer": "https://your-app.com",   # update to your app URL
            "X-Title": "Agent API",                   # update to your app name
        },
    )
