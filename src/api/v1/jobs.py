"""Job listing, detail, and Kanban status management endpoints (/api/v1/jobs)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_app_settings, get_resume_agent_nodes, get_session
from src.core.config import Settings
from src.graph.resume_agent import ResumeAgentNodes, ResumeAgentState, build_resume_agent_graph
from src.models.job import JobPosting, TailoredResumeRecord
from src.schemas.job import (
    ApplicationStatus,
    DeleteResponse,
    JobDetailResponse,
    JobListResponse,
    JobStatusUpdateRequest,
    JobStatusUpdateResponse,
    JobSummaryResponse,
    MatchResult,
    SeniorityLevel,
    WorkModel,
)
from src.schemas.resume import (
    ResumeGenerateRequest,
    TailoredProjectItem,
    TailoredResume,
    TailoredResumeResponse,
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


@router.delete(
    "",
    response_model=DeleteResponse,
    summary="Delete all stored job postings (and their cached tailored resumes)",
)
async def delete_all_jobs(
    session: AsyncSession = Depends(get_session),
) -> DeleteResponse:
    """Clear all job postings from PostgreSQL."""
    total = int((await session.execute(select(func.count(JobPosting.id)))).scalar_one())
    await session.execute(delete(JobPosting))
    await session.commit()
    return DeleteResponse(deleted_count=total)


@router.delete(
    "/{job_id}",
    response_model=DeleteResponse,
    summary="Delete a specific job posting by ID",
)
async def delete_job(
    job_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> DeleteResponse:
    """Delete a single job posting by UUID."""
    row = (
        await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )
    await session.delete(row)
    await session.commit()
    return DeleteResponse(deleted_count=1)


def _to_resume_response(
    record: TailoredResumeRecord,
    cached: bool,
    isolated_key_active: bool,
) -> TailoredResumeResponse:
    projects = [TailoredProjectItem.model_validate(item) for item in record.tailored_projects]
    return TailoredResumeResponse(
        id=record.id,
        job_id=record.job_id,
        headline=record.headline,
        professional_summary=record.professional_summary,
        ats_keywords=record.ats_keywords,
        highlighted_skills=record.highlighted_skills,
        tailored_projects=projects,
        cover_note=record.cover_note,
        markdown_resume=record.markdown_resume,
        ats_score=record.ats_score,
        audit_warnings=record.audit_warnings,
        model_used=record.model_used,
        cached=cached,
        isolated_key_active=isolated_key_active,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get(
    "/{job_id}/resume",
    response_model=TailoredResumeResponse,
    summary="Get cached ATS-optimized tailored resume for a job posting",
)
async def get_tailored_resume(
    job_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> TailoredResumeResponse:
    """Return previously generated tailored resume for this job if cached."""
    record = (
        await session.execute(
            select(TailoredResumeRecord).where(TailoredResumeRecord.job_id == job_id)
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No tailored resume generated yet for job '{job_id}'.",
        )
    return _to_resume_response(
        record=record,
        cached=True,
        isolated_key_active=bool(settings.resume_gemini_api_key.strip()),
    )


@router.post(
    "/{job_id}/resume",
    response_model=TailoredResumeResponse,
    summary="Generate or retrieve cached ATS tailored resume via dedicated Resume Agent",
)
async def generate_tailored_resume(
    job_id: uuid.UUID,
    payload: ResumeGenerateRequest | None = None,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
    resume_nodes: ResumeAgentNodes = Depends(get_resume_agent_nodes),
) -> TailoredResumeResponse:
    """Invoke the dedicated LangGraph Resume Agent for a specific job posting."""
    job_row = (
        await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    ).scalar_one_or_none()
    if job_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )

    req = payload or ResumeGenerateRequest()
    isolated_active = bool(settings.resume_gemini_api_key.strip())

    existing = (
        await session.execute(
            select(TailoredResumeRecord).where(TailoredResumeRecord.job_id == job_id)
        )
    ).scalar_one_or_none()
    if existing is not None and not req.force_regenerate:
        return _to_resume_response(
            record=existing,
            cached=True,
            isolated_key_active=isolated_active,
        )

    compiled_graph = build_resume_agent_graph(resume_nodes)
    initial_state: ResumeAgentState = {
        "job_title": job_row.title,
        "job_company": job_row.company,
        "job_seniority": job_row.seniority,
        "job_work_model": job_row.work_model,
        "job_required_skills": list(job_row.required_skills),
        "job_matched_skills": list(job_row.matched_skills),
        "job_missing_gaps": list(job_row.missing_gaps),
        "job_resume_highlights": list(job_row.resume_highlights),
        "job_raw_description": job_row.raw_description,
        "language": req.language,
    }

    try:
        final_state: ResumeAgentState = await compiled_graph.ainvoke(initial_state)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Resume Agent execution failed: {exc}",
        ) from exc

    tailored: TailoredResume | None = final_state.get("tailored_resume")
    if tailored is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Resume Agent did not return a TailoredResume.",
        )

    ats_score = int(final_state.get("ats_score", 0))
    audit_warnings = list(final_state.get("audit_warnings", []))
    projects_payload = [p.model_dump() for p in tailored.tailored_projects]

    if existing is None:
        record = TailoredResumeRecord(
            job_id=job_row.id,
            headline=tailored.headline,
            professional_summary=tailored.professional_summary,
            ats_keywords=tailored.ats_keywords,
            highlighted_skills=tailored.highlighted_skills,
            tailored_projects=projects_payload,
            cover_note=tailored.cover_note,
            markdown_resume=tailored.markdown_resume,
            ats_score=ats_score,
            audit_warnings=audit_warnings,
            model_used=settings.resume_gemini_model,
        )
        session.add(record)
    else:
        record = existing
        record.headline = tailored.headline
        record.professional_summary = tailored.professional_summary
        record.ats_keywords = tailored.ats_keywords
        record.highlighted_skills = tailored.highlighted_skills
        record.tailored_projects = projects_payload
        record.cover_note = tailored.cover_note
        record.markdown_resume = tailored.markdown_resume
        record.ats_score = ats_score
        record.audit_warnings = audit_warnings
        record.model_used = settings.resume_gemini_model
        record.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(record)

    return _to_resume_response(
        record=record,
        cached=False,
        isolated_key_active=isolated_active,
    )
