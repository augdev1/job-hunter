"""Candidate profile documents and pgvector RAG re-ingestion endpoints (/api/v1/profile)."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_app_settings, get_session
from src.core.config import Settings
from src.core.llm import ResilientGeminiService
from src.graph.rag import ProfileRAGService
from src.models.job import ProfileChunk
from src.schemas.job import (
    ProfileConfigResponse,
    ProfileDocumentSchema,
    ProfileUpdateRequest,
    ProfileUpdateResponse,
)

router = APIRouter(prefix="/profile", tags=["Profile"])


def _read_docs_sync(docs_dir: Path) -> list[ProfileDocumentSchema]:
    if not docs_dir.exists() or not docs_dir.is_dir():
        return []
    docs: list[ProfileDocumentSchema] = []
    for path in sorted(docs_dir.iterdir()):
        if path.is_file() and path.suffix in {".md", ".txt"}:
            docs.append(
                ProfileDocumentSchema(
                    filename=path.name,
                    content=path.read_text(encoding="utf-8"),
                )
            )
    return docs


def _write_profile_docs_sync(
    docs_dir: Path,
    candidate_profile: str,
    projects_portfolio: str,
) -> list[str]:
    docs_dir.mkdir(parents=True, exist_ok=True)
    profile_path = docs_dir / "candidate_profile.md"
    portfolio_path = docs_dir / "projects_portfolio.md"
    profile_path.write_text(candidate_profile.strip() + "\n", encoding="utf-8")
    portfolio_path.write_text(projects_portfolio.strip() + "\n", encoding="utf-8")
    return [profile_path.name, portfolio_path.name]


@router.get(
    "",
    response_model=ProfileConfigResponse,
    summary="Get current candidate profile documents, RAG chunk count, and active rules",
)
async def get_profile_config(
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> ProfileConfigResponse:
    """Return profile documents stored in data/profile_docs/ and RAG index status."""
    docs_dir = Path(settings.profile_docs_dir)
    documents = await asyncio.to_thread(_read_docs_sync, docs_dir)
    indexed_chunks = int((await session.execute(select(func.count(ProfileChunk.id)))).scalar_one())

    return ProfileConfigResponse(
        documents=documents,
        indexed_chunks=indexed_chunks,
        default_search_queries=settings.default_search_queries,
        disallowed_seniorities=sorted(settings.disallowed_seniorities),
        allowed_onsite_regions=sorted(settings.allowed_onsite_regions),
        min_notify_score=settings.min_notify_score,
    )


@router.put(
    "",
    response_model=ProfileUpdateResponse,
    summary="Update candidate profile/portfolio documents and re-index pgvector RAG",
)
async def update_profile_docs(
    payload: ProfileUpdateRequest,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> ProfileUpdateResponse:
    """Save updated Markdown profile documents and optionally re-ingest into pgvector."""
    docs_dir = Path(settings.profile_docs_dir)
    saved_files = await asyncio.to_thread(
        _write_profile_docs_sync,
        docs_dir,
        payload.candidate_profile,
        payload.projects_portfolio,
    )

    if payload.reingest:
        try:
            llm_service = ResilientGeminiService(settings=settings)
            rag_service = ProfileRAGService(embedder=llm_service)
            indexed_chunks = await rag_service.ingest_directory(
                session=session,
                docs_dir=docs_dir,
                replace_existing=True,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Profile saved, but pgvector re-ingestion failed: {exc}",
            ) from exc
    else:
        indexed_chunks = int(
            (await session.execute(select(func.count(ProfileChunk.id)))).scalar_one()
        )

    return ProfileUpdateResponse(saved_files=saved_files, indexed_chunks=indexed_chunks)
