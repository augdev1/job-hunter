"""Observability and operational telemetry endpoints (/api/v1/observability)."""

from __future__ import annotations

from collections import Counter
from typing import cast
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_app_settings, get_session
from src.core.config import Settings
from src.models.job import HuntRun, JobPosting, ProfileChunk
from src.schemas.job import (
    BreakdownItemSchema,
    DiscardedJobSummary,
    HuntRunStatus,
    HuntStatusResponse,
    ObservabilitySummaryResponse,
    SourceCountSchema,
)

router = APIRouter(prefix="/observability", tags=["Observability"])


@router.get(
    "/summary",
    response_model=ObservabilitySummaryResponse,
    summary="Get real-time operational, RAG, and job evaluation telemetry",
)
async def get_observability_summary(
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> ObservabilitySummaryResponse:
    """Aggregate hunt runs, job evaluation scores, sources, and RAG metrics."""
    runs = list(
        (await session.execute(select(HuntRun).order_by(HuntRun.created_at.desc()).limit(50)))
        .scalars()
        .all()
    )
    jobs = list((await session.execute(select(JobPosting))).scalars().all())
    indexed_chunks = int((await session.execute(select(func.count(ProfileChunk.id)))).scalar_one())

    total_runs = len(runs)
    completed_runs = sum(1 for r in runs if r.status == "completed")
    failed_runs = sum(1 for r in runs if r.status == "failed")
    running_runs = sum(1 for r in runs if r.status in {"queued", "running"})

    durations: list[float] = []
    for run in runs:
        if run.started_at is not None and run.completed_at is not None:
            delta = (run.completed_at - run.started_at).total_seconds()
            if delta >= 0:
                durations.append(delta)
    avg_duration = round(sum(durations) / len(durations), 2) if durations else 0.0

    total_jobs = len(jobs)
    compatible_jobs = sum(1 for j in jobs if j.is_compatible)
    approved_jobs = sum(1 for j in jobs if j.is_compatible and j.score >= settings.min_notify_score)
    avg_score = round(sum(j.score for j in jobs) / total_jobs, 1) if total_jobs else 0.0

    domain_counts: Counter[str] = Counter()
    seniority_counts: Counter[str] = Counter()
    work_model_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()

    for job in jobs:
        host = urlsplit(job.url).netloc.lower().removeprefix("www.") or "desconhecido"
        domain_counts[host] += 1
        seniority_counts[job.seniority] += 1
        work_model_counts[job.work_model] += 1
        status_counts[job.application_status] += 1

    recent_runs = [
        HuntStatusResponse(
            run_id=r.id,
            status=cast(HuntRunStatus, r.status),
            queries=r.queries,
            collected_count=r.collected_count,
            deduplicated_count=r.deduplicated_count,
            filtered_count=r.filtered_count,
            approved_count=r.approved_count,
            notified_count=r.notified_count,
            discarded_jobs=[
                DiscardedJobSummary.model_validate(item) for item in (r.discarded_jobs or [])
            ],
            error_message=r.error_message,
            created_at=r.created_at,
            started_at=r.started_at,
            completed_at=r.completed_at,
        )
        for r in runs[:12]
    ]

    return ObservabilitySummaryResponse(
        total_runs=total_runs,
        completed_runs=completed_runs,
        failed_runs=failed_runs,
        running_runs=running_runs,
        total_jobs=total_jobs,
        compatible_jobs=compatible_jobs,
        approved_jobs=approved_jobs,
        avg_score=avg_score,
        avg_hunt_duration_seconds=avg_duration,
        indexed_profile_chunks=indexed_chunks,
        llm_model=settings.gemini_model,
        embedding_model=settings.gemini_embedding_model,
        search_provider=settings.search_provider,
        observability_provider=settings.observability_provider,
        top_sources=[
            SourceCountSchema(domain=domain, count=count)
            for domain, count in domain_counts.most_common(10)
        ],
        seniority_breakdown=[
            BreakdownItemSchema(label=label, count=count)
            for label, count in seniority_counts.most_common()
        ],
        work_model_breakdown=[
            BreakdownItemSchema(label=label, count=count)
            for label, count in work_model_counts.most_common()
        ],
        status_breakdown=[
            BreakdownItemSchema(label=label, count=count)
            for label, count in status_counts.most_common()
        ],
        recent_runs=recent_runs,
    )
