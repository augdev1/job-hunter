"""Shared pytest fixtures and deterministic fakes for unit and integration tests."""

from __future__ import annotations

import hashlib
import os
from collections.abc import AsyncGenerator
from typing import TypeVar

import pytest
import pytest_asyncio
from pydantic import BaseModel
from sqlalchemy import text
from src.core.config import Settings
from src.core.database import Base, DatabaseManager, reset_db_manager
from src.schemas.job import MatchResult, ParsedJob

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class FakeEmbedder:
    """Deterministic local embedder producing 768-dimensional unit-like vectors at zero cost."""

    def __init__(self, dimension: int = 768) -> None:
        self._dimension = dimension

    def _vectorize(self, content: str) -> list[float]:
        vec = [0.0] * self._dimension
        tokens = content.lower().split()
        if not tokens:
            return vec
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self._dimension
            vec[idx] += 1.0
        norm = sum(v * v for v in vec) ** 0.5
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    async def embed_text(self, text_value: str) -> list[float]:
        return self._vectorize(text_value)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vectorize(item) for item in texts]


class FakeStructuredLLM:
    """Deterministic structured-output LLM fake for zero-cost integration testing."""

    def __init__(
        self,
        parsed_by_substring: dict[str, ParsedJob | Exception],
        match_by_substring: dict[str, MatchResult | Exception],
    ) -> None:
        self._parsed_by_substring = parsed_by_substring
        self._match_by_substring = match_by_substring
        self.calls: list[tuple[str, str]] = []

    async def invoke_structured(
        self,
        prompt: str,
        schema: type[SchemaT],
        system_prompt: str | None = None,
    ) -> SchemaT:
        del system_prompt
        self.calls.append((schema.__name__, prompt))

        mapping = self._parsed_by_substring if schema is ParsedJob else self._match_by_substring
        for key, response in mapping.items():
            if key in prompt:
                if isinstance(response, Exception):
                    raise response
                return schema.model_validate(response.model_dump())

        raise ValueError(f"No scripted response matched prompt for schema {schema.__name__}")


class RecordingNotifier:
    """In-memory notifier that records every delivered notification."""

    def __init__(self) -> None:
        self.notifications: list[tuple[ParsedJob, MatchResult]] = []

    async def notify(self, job: ParsedJob, match: MatchResult) -> bool:
        self.notifications.append((job, match))
        return True


@pytest.fixture
def test_settings() -> Settings:
    """Return isolated test settings."""
    db_url = os.environ.get("TEST_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    return Settings(
        APP_ENV="test",
        DATABASE_URL=db_url,
        GEMINI_API_KEY="test-key-not-used",
        SEARCH_PROVIDER="mock",
        NOTIFIER_BACKEND="log",
        OBSERVABILITY_PROVIDER="none",
        DISALLOWED_SENIORITIES="pleno,senior",
        ALLOWED_ONSITE_REGIONS="sao paulo,sp,campinas",
        MIN_NOTIFY_SCORE=75,
        PROFILE_DOCS_DIR="data/profile_docs",
    )


@pytest_asyncio.fixture
async def db_manager(test_settings: Settings) -> AsyncGenerator[DatabaseManager, None]:
    """Provide an initialized DatabaseManager (PostgreSQL+pgvector in CI or SQLite locally)."""
    manager = DatabaseManager(test_settings.database_url)
    reset_db_manager(manager)

    async with manager.engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    try:
        yield manager
    finally:
        async with manager.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await manager.close()
        reset_db_manager(None)
