"""Async SQLAlchemy 2.0 database engine, session management, and health checks."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from src.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


class DatabaseManager:
    """Manages async SQLAlchemy engine and session factory lifecycle."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._engine: AsyncEngine = create_async_engine(
            database_url,
            pool_pre_ping=True,
            echo=False,
        )
        self._session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    @property
    def engine(self) -> AsyncEngine:
        """Return underlying AsyncEngine."""
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Return async session factory."""
        return self._session_factory

    async def check_health(self) -> bool:
        """Execute lightweight SELECT 1 query to verify database connectivity."""
        try:
            async with self._engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception as exc:
            logger.error("Database health check failed: %s", exc)
            return False

    async def close(self) -> None:
        """Dispose engine connection pool."""
        await self._engine.dispose()


_db_manager: DatabaseManager | None = None


def get_db_manager(settings: Settings | None = None) -> DatabaseManager:
    """Return singleton DatabaseManager instance."""
    global _db_manager
    if _db_manager is None:
        resolved = settings or get_settings()
        _db_manager = DatabaseManager(resolved.database_url)
    return _db_manager


def reset_db_manager(manager: DatabaseManager | None = None) -> None:
    """Replace or clear global DatabaseManager (used in tests and lifecycle shutdown)."""
    global _db_manager
    _db_manager = manager


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async database session."""
    manager = get_db_manager()
    async with manager.session_factory() as session:
        yield session
