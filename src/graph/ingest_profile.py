"""CLI helper to ingest data/profile_docs/ into PostgreSQL pgvector."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from src.core.config import get_settings
from src.core.database import DatabaseManager
from src.core.llm import ResilientGeminiService
from src.graph.rag import ProfileRAGService

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    """Ingest candidate profile documents replacing existing chunks."""
    settings = get_settings()
    db_manager = DatabaseManager(settings.database_url)
    llm_service = ResilientGeminiService(settings=settings)
    rag_service = ProfileRAGService(embedder=llm_service)

    try:
        async with db_manager.session_factory() as session:
            count = await rag_service.ingest_directory(
                session=session,
                docs_dir=Path(settings.profile_docs_dir),
                replace_existing=True,
            )
            logger.info("Profile RAG ingestion completed: %d chunks stored.", count)
    finally:
        await db_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
