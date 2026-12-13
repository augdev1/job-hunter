"""SQLAlchemy 2.0 ORM models for hunt runs, job postings, and profile RAG chunks."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


JSONType = JSON().with_variant(JSONB(), "postgresql")
EmbeddingVectorType: Any = Vector(768).with_variant(JSON(), "sqlite")


class HuntRun(Base):
    """Tracks execution lifecycle and aggregate metrics of a job hunt run."""

    __tablename__ = "hunt_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued", index=True)
    queries: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    collected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deduplicated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filtered_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    approved_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notified_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discarded_jobs: Mapped[list[dict[str, str]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    jobs: Mapped[list[JobPosting]] = relationship(
        back_populates="hunt_run",
        passive_deletes=True,
    )


class JobPosting(Base):
    """Persists evaluated job postings with deduplication hash and match details."""

    __tablename__ = "job_postings"
    __table_args__ = (
        Index("ix_job_postings_score_compatible", "score", "is_compatible"),
        Index("ix_job_postings_filters", "seniority", "work_model", "is_compatible"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hunt_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    url_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    seniority: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    work_model: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    required_skills: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    eliminatory_requirements: Mapped[list[str]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    raw_description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # MatchResult fields
    score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    is_compatible: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    matched_skills: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    missing_gaps: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    resume_highlights: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # Application tracking for frontend Kanban/Dashboard
    application_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="new", index=True
    )
    notified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    hunt_run: Mapped[HuntRun | None] = relationship(back_populates="jobs")


class ProfileChunk(Base):
    """Stores chunked candidate profile documents and pgvector embeddings for hybrid RAG."""

    __tablename__ = "profile_chunks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_file: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    embedding: Mapped[list[float]] = mapped_column(EmbeddingVectorType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class TailoredResumeRecord(Base):
    """Caches ATS-optimized tailored resumes generated per job posting."""

    __tablename__ = "tailored_resumes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("job_postings.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    headline: Mapped[str] = mapped_column(String(300), nullable=False)
    professional_summary: Mapped[str] = mapped_column(Text, nullable=False)
    ats_keywords: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    highlighted_skills: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    tailored_projects: Mapped[list[dict[str, object]]] = mapped_column(
        JSONType, nullable=False, default=list
    )
    cover_note: Mapped[str] = mapped_column(Text, nullable=False)
    markdown_resume: Mapped[str] = mapped_column(Text, nullable=False)
    ats_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    audit_warnings: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False, default="gemini-2.5-flash")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
