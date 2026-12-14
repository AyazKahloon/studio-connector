"""Settings, read from environment variables (and the repo-root .env in dev)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    # Public HTTPS origin the hosts reach us at (tunnel in dev, Cloud Run in prod).
    public_base_url: str = "http://localhost:8000"
    database_url: str = "postgresql+asyncpg://studio:studio@127.0.0.1:5432/studio"
    test_database_url: str | None = None
    widget_html_path: Path = REPO_ROOT / "widget" / "dist" / "studio.html"

    @property
    def mcp_resource_url(self) -> str:
        """Canonical MCP server URL; later also the OAuth token audience."""
        return self.public_base_url.rstrip("/") + "/mcp"

    @property
    def public_host(self) -> str:
        return urlsplit(self.public_base_url).netloc


@lru_cache
def get_settings() -> Settings:
    return Settings()
