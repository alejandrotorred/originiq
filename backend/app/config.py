"""App settings, read from environment variables or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]

# The product's display name lives here (backend) and in frontend/lib/copy.ts (UI).
APP_DISPLAY_NAME = "OriginIQ"
APP_VERSION = "0.1.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    database_url: str | None = None
    cors_origins: str = "http://localhost:3000"
    # Optional LLM (D-008): "none" (default) or "ollama". See app/llm/.
    llm_provider: str = "none"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:3b"
    llm_timeout_seconds: float = 60.0
    # Uploaded PDFs are saved here as <workspace id>/<sha256>.pdf (git-ignored).
    upload_dir: Path = REPO_ROOT / "data" / "uploads"

    # Sign-in (D-032). Empty access_code = no sign-in (local development only).
    # Production refuses to start without both values (see check_production_settings).
    access_code: str = ""
    session_secret: str = ""
    session_hours: float = 8.0

    # Rate limits per client address, requests per minute (D-033).
    rate_limits_enabled: bool = True
    rate_limit_default: int = 300
    rate_limit_heavy: int = 20
    rate_limit_sign_in: int = 10
    # Wrong access codes from all clients together per minute; then sign-in pauses.
    failed_sign_in_limit: int = 30

    # PDF reading in a separate process (D-035): "auto" = process outside development.
    pdf_isolation: str = "auto"
    pdf_timeout_seconds: float = 20.0
    pdf_memory_mb: int = 1024  # address-space cap for the child (Linux/macOS only)
    pdf_max_parallel: int = 2

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def auth_required(self) -> bool:
        return bool(self.access_code)

    @property
    def pdf_in_process(self) -> bool:
        if self.pdf_isolation == "auto":
            return self.app_env != "development"
        return self.pdf_isolation == "process"


MIN_SECRET_LENGTH = 32
# 16 random characters from letters and digits is about 95 bits: far beyond guessing
# at 30 tries a minute. Generate one; do not pick a word.
MIN_ACCESS_CODE_LENGTH = 16


def check_production_settings(settings: Settings) -> list[str]:
    """Problems that make the settings unsafe to serve to the internet (empty = fine).

    Applies when APP_ENV is anything but "development", so a typo fails closed.
    """
    if settings.app_env == "development":
        return []
    problems = []
    if len(settings.access_code) < MIN_ACCESS_CODE_LENGTH:
        problems.append(
            f"ACCESS_CODE must be set (at least {MIN_ACCESS_CODE_LENGTH} random characters)."
        )
    if len(settings.session_secret) < MIN_SECRET_LENGTH:
        problems.append(f"SESSION_SECRET must be at least {MIN_SECRET_LENGTH} characters.")
    if not settings.rate_limits_enabled:
        problems.append("RATE_LIMITS_ENABLED must stay on.")
    if any("localhost" in o or "127.0.0.1" in o for o in settings.cors_origin_list):
        problems.append("CORS_ORIGINS must list only the deployed frontend address.")
    return problems


@lru_cache
def get_settings() -> Settings:
    return Settings()
