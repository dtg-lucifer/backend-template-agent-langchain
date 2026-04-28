"""
Central configuration — reads from environment variables via pydantic-settings.

All settings have sensible defaults for local development.
Add new settings here; never read os.environ directly in business logic.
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

    # ─── OpenAI (production) ──────────────────────────────────────────────────
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_chat_model: str = "gpt-4o-mini"

    # ─── Gemini (development) ─────────────────────────────────────────────────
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
    def use_gemini(self) -> bool:
        """
        Use Gemini in development (free tier), OpenAI in production.
        Falls back to OpenAI if GEMINI_API_KEY is not set even in dev.
        """
        return self.is_development and bool(self.gemini_api_key)


# Singleton — import this everywhere
settings = Settings()
