"""LangGraph deterministic state definitions."""

from __future__ import annotations

import uuid
from typing import Literal, TypedDict

from pydantic import BaseModel, Field

from src.schemas.job import MatchResult, ParsedJob


class RawJobPosting(BaseModel):
    """Raw job posting payload returned by a search provider."""

    url: str = Field(..., min_length=1)
    title_hint: str = ""
    company_hint: str = ""
    location_hint: str | None = None
    content: str = Field(..., min_length=1)
    source: str = "unknown"


class DiscardedJobRecord(BaseModel):
    """Record of a job discarded during parsing or deterministic gatekeeping."""

    url: str
    stage: Literal["parser", "gatekeeper", "matcher"]
    reason: str


class EvaluatedJobRecord(BaseModel):
    """Record of a job that passed gatekeeping and completed RAG evaluation."""

    job_id: uuid.UUID | None = None
    parsed_job: ParsedJob
    match_result: MatchResult
    notified: bool = False


class JobHunterState(TypedDict, total=False):
    """Deterministic state shared across LangGraph StateGraph nodes."""

    run_id: str
    queries: list[str]
    include_domains: list[str] | None
    pending_raw_jobs: list[RawJobPosting]
    current_index: int
    current_raw_job: RawJobPosting | None
    current_parsed_job: ParsedJob | None
    current_match_result: MatchResult | None
    current_error: str | None
    current_discard_stage: Literal["parser", "gatekeeper", "matcher"] | None
    collected_count: int
    deduplicated_count: int
    filtered_count: int
    approved_count: int
    notified_count: int
    evaluated_jobs: list[EvaluatedJobRecord]
    discarded_jobs: list[DiscardedJobRecord]
