"""Hybrid RAG service over candidate profile documents using pgvector + keyword search."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import math
import re
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.llm import EmbeddingProtocol
from src.models.job import ProfileChunk

logger = logging.getLogger(__name__)

_TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9_+#]+")


def chunk_text(text: str, max_chars: int = 800, overlap_chars: int = 120) -> list[str]:
    """Split text into overlapping chunks preferring paragraph boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
            continue

        if current:
            chunks.append(current)
            tail = current[-overlap_chars:].strip() if overlap_chars > 0 else ""
            current = f"{tail}\n\n{paragraph}".strip() if tail else paragraph
        else:
            # Single paragraph exceeds max_chars; slice with overlap.
            step = max(1, max_chars - overlap_chars)
            for start in range(0, len(paragraph), step):
                piece = paragraph[start : start + max_chars].strip()
                if piece:
                    chunks.append(piece)
            current = ""

    if current:
        chunks.append(current)

    return chunks


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 60,
    top_n: int = 4,
) -> list[str]:
    """Fuse multiple ranked ID lists using Reciprocal Rank Fusion (RRF)."""
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, item_id in enumerate(ranked, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)

    ordered = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
    return [item_id for item_id, _ in ordered[:top_n]]


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _keyword_overlap_score(query: str, document: str) -> float:
    query_tokens = {tok.lower() for tok in _TOKEN_PATTERN.findall(query) if len(tok) > 1}
    if not query_tokens:
        return 0.0
    doc_tokens = {tok.lower() for tok in _TOKEN_PATTERN.findall(document) if len(tok) > 1}
    if not doc_tokens:
        return 0.0
    overlap = len(query_tokens & doc_tokens)
    return overlap / len(query_tokens)


def _load_profile_documents_sync(docs_dir: Path) -> list[tuple[str, str]]:
    """Read Markdown and text documents from disk (intended for asyncio.to_thread)."""
    if not docs_dir.exists() or not docs_dir.is_dir():
        return []
    files = sorted(
        path for path in docs_dir.iterdir() if path.is_file() and path.suffix in {".md", ".txt"}
    )
    return [(file_path.name, file_path.read_text(encoding="utf-8")) for file_path in files]


class ProfileRAGService:
    """Manages ingestion and hybrid (semantic + keyword) retrieval of candidate profile docs."""

    def __init__(self, embedder: EmbeddingProtocol) -> None:
        self._embedder = embedder

    async def ingest_directory(
        self,
        session: AsyncSession,
        docs_dir: Path,
        replace_existing: bool = False,
    ) -> int:
        """Ingest Markdown and text files from docs_dir into profile_chunks idempotently."""
        documents = await asyncio.to_thread(_load_profile_documents_sync, docs_dir)
        if not documents:
            logger.warning("No profile documents (.md/.txt) found in %s", docs_dir)
            return 0

        if replace_existing:
            await session.execute(delete(ProfileChunk))
            await session.commit()
            existing_hashes: set[str] = set()
        else:
            existing_hashes_result = await session.execute(select(ProfileChunk.content_hash))
            existing_hashes = set(existing_hashes_result.scalars().all())

        pending_chunks: list[tuple[str, int, str, str]] = []
        for file_name, raw_text in documents:
            for idx, chunk in enumerate(chunk_text(raw_text)):
                content_hash = hashlib.sha256(f"{file_name}:{chunk}".encode()).hexdigest()
                if content_hash not in existing_hashes:
                    pending_chunks.append((file_name, idx, chunk, content_hash))

        if not pending_chunks:
            return 0

        vectors = await self._embedder.embed_documents([item[2] for item in pending_chunks])
        for (source_file, idx, content, content_hash), vector in zip(
            pending_chunks, vectors, strict=True
        ):
            session.add(
                ProfileChunk(
                    source_file=source_file,
                    chunk_index=idx,
                    content=content,
                    content_hash=content_hash,
                    embedding=vector,
                )
            )
        await session.commit()
        logger.info("Ingested %d new profile chunks from %s.", len(pending_chunks), docs_dir)
        return len(pending_chunks)

    async def hybrid_search(
        self,
        session: AsyncSession,
        query: str,
        top_k: int = 4,
    ) -> list[str]:
        """Retrieve top_k profile chunks combining semantic vector similarity and keyword rank."""
        bind = session.get_bind()
        dialect_name = bind.dialect.name if bind is not None else "unknown"

        if dialect_name == "postgresql":
            return await self._hybrid_search_postgres(session=session, query=query, top_k=top_k)
        return await self._hybrid_search_fallback(session=session, query=query, top_k=top_k)

    async def _hybrid_search_postgres(
        self,
        session: AsyncSession,
        query: str,
        top_k: int,
    ) -> list[str]:
        candidate_limit = max(top_k * 3, 10)
        query_vector = await self._embedder.embed_text(query)

        semantic_stmt = (
            select(ProfileChunk)
            .order_by(ProfileChunk.embedding.cosine_distance(query_vector))
            .limit(candidate_limit)
        )
        semantic_rows = list((await session.execute(semantic_stmt)).scalars().all())

        ts_vector = func.to_tsvector("simple", ProfileChunk.content)
        ts_query = func.plainto_tsquery("simple", query)
        keyword_rank = func.ts_rank_cd(ts_vector, ts_query)
        keyword_stmt = (
            select(ProfileChunk)
            .where(ts_vector.op("@@")(ts_query))
            .order_by(keyword_rank.desc())
            .limit(candidate_limit)
        )
        keyword_rows = list((await session.execute(keyword_stmt)).scalars().all())

        chunk_map: dict[str, ProfileChunk] = {}
        for row in semantic_rows + keyword_rows:
            chunk_map[str(row.id)] = row

        if not chunk_map:
            return []

        fused_ids = reciprocal_rank_fusion(
            ranked_lists=[
                [str(row.id) for row in semantic_rows],
                [str(row.id) for row in keyword_rows],
            ],
            top_n=top_k,
        )
        return [chunk_map[chunk_id].content for chunk_id in fused_ids if chunk_id in chunk_map]

    async def _hybrid_search_fallback(
        self,
        session: AsyncSession,
        query: str,
        top_k: int,
    ) -> list[str]:
        rows = list((await session.execute(select(ProfileChunk))).scalars().all())
        if not rows:
            return []

        query_vector = await self._embedder.embed_text(query)
        semantic_ranked = sorted(
            rows,
            key=lambda row: _cosine_similarity(query_vector, list(row.embedding)),
            reverse=True,
        )
        keyword_ranked = sorted(
            rows,
            key=lambda row: _keyword_overlap_score(query, row.content),
            reverse=True,
        )

        chunk_map = {str(row.id): row for row in rows}
        fused_ids = reciprocal_rank_fusion(
            ranked_lists=[
                [str(row.id) for row in semantic_ranked],
                [str(row.id) for row in keyword_ranked],
            ],
            top_n=top_k,
        )
        return [chunk_map[chunk_id].content for chunk_id in fused_ids if chunk_id in chunk_map]
