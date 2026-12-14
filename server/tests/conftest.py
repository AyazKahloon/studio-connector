from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        public_base_url="https://studio.example.test",
        database_url=Settings().test_database_url or "postgresql+asyncpg://invalid:invalid@127.0.0.1:1/none",
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    # `with` runs the lifespan, which starts the MCP session manager.
    with TestClient(create_app(settings), base_url="http://localhost") as c:
        yield c
