"""FastAPI dependency providers for database sessions, settings, and agent graph nodes."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import Settings, get_settings
from src.core.database import DatabaseManager, get_db_manager
from src.core.llm import ResilientGeminiService
from src.graph.nodes import JobHunterNodes
from src.graph.rag import ProfileRAGService
from src.graph.resume_agent import ResumeAgentNodes, build_resume_gemini_service
from src.tools.notifier import build_notifier
from src.tools.search_jobs import build_search_provider


def get_app_settings() -> Settings:
    """Dependency returning application settings."""
    return get_settings()


def get_database_manager(
    settings: Settings = Depends(get_app_settings),
) -> DatabaseManager:
    """Dependency returning the active DatabaseManager."""
    return get_db_manager(settings)


async def get_session(
    db_manager: DatabaseManager = Depends(get_database_manager),
) -> AsyncGenerator[AsyncSession, None]:
    """Dependency yielding an async SQLAlchemy session."""
    async with db_manager.session_factory() as session:
        yield session


def get_job_hunter_nodes(
    settings: Settings = Depends(get_app_settings),
    db_manager: DatabaseManager = Depends(get_database_manager),
) -> JobHunterNodes:
    """Construct JobHunterNodes with configured LLM, RAG, search, and notifier services."""
    gemini_service = ResilientGeminiService(settings=settings)
    rag_service = ProfileRAGService(embedder=gemini_service)
    search_provider = build_search_provider(settings=settings)
    notifier = build_notifier(settings=settings)
    return JobHunterNodes(
        session_factory=db_manager.session_factory,
        llm=gemini_service,
        search_provider=search_provider,
        rag_service=rag_service,
        notifier=notifier,
        settings=settings,
    )


def get_resume_agent_nodes(
    settings: Settings = Depends(get_app_settings),
    db_manager: DatabaseManager = Depends(get_database_manager),
) -> ResumeAgentNodes:
    """Construct dedicated ResumeAgentNodes with optional isolated Gemini API key."""
    resume_gemini = build_resume_gemini_service(settings=settings)
    rag_service = ProfileRAGService(embedder=resume_gemini)
    return ResumeAgentNodes(
        session_factory=db_manager.session_factory,
        llm=resume_gemini,
        rag_service=rag_service,
        settings=settings,
    )
