"""
Central configuration — reads from environment variables via pydantic-settings.

All settings have sensible defaults for local development.
Add new settings here; never read os.environ directly in business logic.

LLM routing strategy
--------------------
All LLM tasks use OpenRouter (OPENROUTER_API_KEY required).

  Chat agent (tool calling)   → OPENROUTER_REASONING_MODEL
  Structured JSON generation  → OPENROUTER_GENERAL_MODEL
  Deep reasoning / evaluation → OPENROUTER_REASONING_MODEL

Why OpenRouter for the chat agent?
  create_openai_tools_agent requires OpenAI's function-calling format.
  Gemini uses a different tool format — the agent executor crashes.
  OpenRouter is OpenAI-API-compatible and works correctly.

Gemini and OpenAI keys are kept as optional fallbacks.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Server ───────────────────────────────────────────────────────────────
    app_port: int = 8000
    app_env: str = "development"   # "development" | "production"
    log_level: str = "debug"

    # ─── OpenRouter (primary — all tasks) ─────────────────────────────────────
    openrouter_api_key: str = ""
    # Reasoning model — chat agent, evaluation, vision, analysis
    openrouter_reasoning_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
    # General model — structured JSON output, plan generation
    openrouter_general_model: str = "openai/gpt-4o-mini"

    # ─── OpenAI (optional fallback) ───────────────────────────────────────────
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_chat_model: str = "gpt-4o-mini"

    # ─── Gemini (optional fallback) ───────────────────────────────────────────
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_chat_model: str = "gemini-2.0-flash"

    # ─── Backend API ──────────────────────────────────────────────────────────
    # The service this agent calls as tools (e.g. your Node.js/Express backend)
    backend_base_url: str = "http://localhost:3000"

    # ─── Redis ────────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379"
    ai_cache_ttl: int = 300  # seconds

    # ─── Agent ────────────────────────────────────────────────────────────────
    agent_max_iterations: int = 5
    chat_history_limit: int = 20

    # ─── Computed properties ──────────────────────────────────────────────────

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def has_openrouter(self) -> bool:
        return bool(self.openrouter_api_key)

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key)

    # Legacy compat — kept so existing code that checks use_gemini still works
    @property
    def use_gemini(self) -> bool:
        return self.has_gemini and not self.has_openrouter


# Singleton — import this everywhere
settings = Settings()
