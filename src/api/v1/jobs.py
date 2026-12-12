"""Job listing, detail, and Kanban status management endpoints (/api/v1/jobs)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_session
from src.models.job import JobPosting
from src.schemas.job import (
    ApplicationStatus,
    JobDetailResponse,
    JobListResponse,
    JobStatusUpdateRequest,
    JobStatusUpdateResponse,
    JobSummaryResponse,
    MatchResult,
    SeniorityLevel,
    WorkModel,
)

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get(
    "",
    response_model=JobListResponse,
    summary="List processed jobs with pagination and filters",
)
async def list_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    run_id: uuid.UUID | None = Query(default=None),
    min_score: int | None = Query(default=None, ge=0, le=100),
    seniority: SeniorityLevel | None = Query(default=None),
    work_model: WorkModel | None = Query(default=None),
    is_compatible: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> JobListResponse:
    """Return a paginated, filtered list of evaluated job postings."""
    stmt = select(JobPosting)
    count_stmt = select(func.count(JobPosting.id))

    if run_id is not None:
        stmt = stmt.where(JobPosting.run_id == run_id)
        count_stmt = count_stmt.where(JobPosting.run_id == run_id)
    if min_score is not None:
        stmt = stmt.where(JobPosting.score >= min_score)
        count_stmt = count_stmt.where(JobPosting.score >= min_score)
    if seniority is not None:
        stmt = stmt.where(JobPosting.seniority == seniority)
        count_stmt = count_stmt.where(JobPosting.seniority == seniority)
    if work_model is not None:
        stmt = stmt.where(JobPosting.work_model == work_model)
        count_stmt = count_stmt.where(JobPosting.work_model == work_model)
    if is_compatible is not None:
        stmt = stmt.where(JobPosting.is_compatible.is_(is_compatible))
        count_stmt = count_stmt.where(JobPosting.is_compatible.is_(is_compatible))

    total = int((await session.execute(count_stmt)).scalar_one())
    rows = list(
        (
            await session.execute(
                stmt.order_by(JobPosting.score.desc(), JobPosting.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        .scalars()
        .all()
    )

    items = [
        JobSummaryResponse(
            id=row.id,
            run_id=row.run_id,
            title=row.title,
            company=row.company,
            url=row.url,
            seniority=cast(SeniorityLevel, row.seniority),
            work_model=cast(WorkModel, row.work_model),
            location=row.location,
            score=row.score,
            is_compatible=row.is_compatible,
            application_status=cast(ApplicationStatus, row.application_status),
            notified=row.notified,
            created_at=row.created_at,
        )
        for row in rows
    ]

    return JobListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/regional-match",
    response_model=JobListResponse,
    summary="List jobs that are remote anywhere OR hybrid in the target region (default: Manaus)",
)
async def list_jobs_regional_match(
    region: str = Query(
        default="manaus",
        min_length=2,
        description=(
            "Target city/region where hybrid jobs are accepted; "
            "outside this region only remote jobs match."
        ),
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    min_score: int | None = Query(default=None, ge=0, le=100),
    seniority: SeniorityLevel | None = Query(default=None),
    is_compatible: bool | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> JobListResponse:
    """Return remote jobs from anywhere plus hybrid jobs located in the specified region."""
    normalized_region = region.strip().lower()
    region_tokens = [tok.strip() for tok in normalized_region.split(",") if tok.strip()]
    if "manaus" in region_tokens and "amazonas" not in region_tokens:
        region_tokens.append("amazonas")

    location_matches = or_(
        *[func.lower(func.coalesce(JobPosting.location, "")).contains(tok) for tok in region_tokens]
    )
    regional_condition = or_(
        JobPosting.work_model == "remoto",
        and_(JobPosting.work_model == "hibrido", location_matches),
    )

    stmt = select(JobPosting).where(regional_condition)
    count_stmt = select(func.count(JobPosting.id)).where(regional_condition)

    if min_score is not None:
        stmt = stmt.where(JobPosting.score >= min_score)
        count_stmt = count_stmt.where(JobPosting.score >= min_score)
    if seniority is not None:
        stmt = stmt.where(JobPosting.seniority == seniority)
        count_stmt = count_stmt.where(JobPosting.seniority == seniority)
    if is_compatible is not None:
        stmt = stmt.where(JobPosting.is_compatible.is_(is_compatible))
        count_stmt = count_stmt.where(JobPosting.is_compatible.is_(is_compatible))

    total = int((await session.execute(count_stmt)).scalar_one())
    rows = list(
        (
            await session.execute(
                stmt.order_by(JobPosting.score.desc(), JobPosting.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        .scalars()
        .all()
    )

    items = [
        JobSummaryResponse(
            id=row.id,
            run_id=row.run_id,
            title=row.title,
            company=row.company,
            url=row.url,
            seniority=cast(SeniorityLevel, row.seniority),
            work_model=cast(WorkModel, row.work_model),
            location=row.location,
            score=row.score,
            is_compatible=row.is_compatible,
            application_status=cast(ApplicationStatus, row.application_status),
            notified=row.notified,
            created_at=row.created_at,
        )
        for row in rows
    ]

    return JobListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/{job_id}",
    response_model=JobDetailResponse,
    summary="Get full details of a processed job posting",
)
async def get_job_detail(
    job_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> JobDetailResponse:
    """Return full job metadata, MatchResult, missing_gaps, and resume_highlights."""
    row = (
        await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )

    match_result = MatchResult(
        score=row.score,
        is_compatible=row.is_compatible,
        matched_skills=row.matched_skills,
        missing_gaps=row.missing_gaps,
        resume_highlights=row.resume_highlights,
        reasoning=row.reasoning,
    )

    return JobDetailResponse(
        id=row.id,
        run_id=row.run_id,
        title=row.title,
        company=row.company,
        url=row.url,
        seniority=cast(SeniorityLevel, row.seniority),
        work_model=cast(WorkModel, row.work_model),
        location=row.location,
        required_skills=row.required_skills,
        eliminatory_requirements=row.eliminatory_requirements,
        match_result=match_result,
        missing_gaps=row.missing_gaps,
        resume_highlights=row.resume_highlights,
        application_status=cast(ApplicationStatus, row.application_status),
        notified=row.notified,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.patch(
    "/{job_id}/status",
    response_model=JobStatusUpdateResponse,
    summary="Update application tracking status of a job posting",
)
async def update_job_status(
    job_id: uuid.UUID,
    payload: JobStatusUpdateRequest,
    session: AsyncSession = Depends(get_session),
) -> JobStatusUpdateResponse:
    """Update job application status (new, saved, applied, discarded)."""
    row = (
        await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )

    row.application_status = payload.status
    row.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(row)

    return JobStatusUpdateResponse(
        id=row.id,
        application_status=payload.status,
        updated_at=row.updated_at,
    )
