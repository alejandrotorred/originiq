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
    llm_provider: str = "none"
    # Uploaded PDFs are saved here as <workspace id>/<sha256>.pdf (git-ignored).
    upload_dir: Path = REPO_ROOT / "data" / "uploads"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
