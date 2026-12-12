"""Strict Pydantic v2 contracts for the dedicated ATS Resume Agent."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TailoredProjectItem(BaseModel):
    """A real candidate project reordered and framed for a specific target job."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=200)
    repository_url: str | None = Field(default=None, max_length=300)
    stack: list[str] = Field(default_factory=list)
    impact_bullets: list[str] = Field(default_factory=list)


class TailoredResume(BaseModel):
    """Structured output contract produced by the Resume Agent Writer node."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    headline: str = Field(..., min_length=3, max_length=300)
    professional_summary: str = Field(..., min_length=30)
    ats_keywords: list[str] = Field(default_factory=list)
    highlighted_skills: list[str] = Field(default_factory=list)
    tailored_projects: list[TailoredProjectItem] = Field(default_factory=list)
    cover_note: str = Field(..., min_length=20)
    markdown_resume: str = Field(..., min_length=100)


class ResumeGenerateRequest(BaseModel):
    """Request payload for POST /api/v1/jobs/{job_id}/resume."""

    force_regenerate: bool = Field(
        default=False,
        description="When true, bypasses PostgreSQL cache and invokes the Resume Agent again.",
    )
    language: str = Field(
        default="pt-BR",
        pattern=r"^(pt-BR|en-US)$",
        description="Target language for the tailored resume (pt-BR or en-US).",
    )


class TailoredResumeResponse(BaseModel):
    """API response model for tailored resume generation and retrieval."""

    id: uuid.UUID
    job_id: uuid.UUID
    headline: str
    professional_summary: str
    ats_keywords: list[str]
    highlighted_skills: list[str]
    tailored_projects: list[TailoredProjectItem]
    cover_note: str
    markdown_resume: str
    ats_score: int = Field(..., ge=0, le=100)
    audit_warnings: list[str]
    model_used: str
    cached: bool
    isolated_key_active: bool
    created_at: datetime
    updated_at: datetime
