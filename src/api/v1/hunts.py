"""Hunt execution endpoints (/api/v1/hunts)."""

from __future__ import annotations

import uuid
from typing import cast

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import (
    get_app_settings,
    get_database_manager,
    get_job_hunter_nodes,
    get_session,
)
from src.core.config import Settings
from src.core.database import DatabaseManager
from src.core.llm import ResilientGeminiService
from src.graph.nodes import JobHunterNodes
from src.graph.rag import ProfileRAGService
from src.graph.workflow import execute_hunt_run
from src.models.job import HuntRun
from src.schemas.job import (
    DeleteResponse,
    DiscardedJobSummary,
    HuntListResponse,
    HuntRunStatus,
    HuntStatusResponse,
    HuntTriggerRequest,
    HuntTriggerResponse,
)
from src.tools.notifier import build_notifier
from src.tools.search_jobs import build_search_provider, resolve_include_domains

router = APIRouter(prefix="/hunts", tags=["Hunts"])


def _to_hunt_status_response(run_row: HuntRun) -> HuntStatusResponse:
    discarded = [
        DiscardedJobSummary.model_validate(item) for item in (run_row.discarded_jobs or [])
    ]
    return HuntStatusResponse(
        run_id=run_row.id,
        status=cast(HuntRunStatus, run_row.status),
        queries=run_row.queries,
        collected_count=run_row.collected_count,
        deduplicated_count=run_row.deduplicated_count,
        filtered_count=run_row.filtered_count,
        approved_count=run_row.approved_count,
        notified_count=run_row.notified_count,
        discarded_jobs=discarded,
        error_message=run_row.error_message,
        created_at=run_row.created_at,
        started_at=run_row.started_at,
        completed_at=run_row.completed_at,
    )


@router.get(
    "",
    response_model=HuntListResponse,
    summary="List recent job hunt runs",
)
async def list_hunts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> HuntListResponse:
    """Return recent hunt runs ordered by creation timestamp descending."""
    total = int((await session.execute(select(func.count(HuntRun.id)))).scalar_one())
    rows = list(
        (
            await session.execute(
                select(HuntRun).order_by(HuntRun.created_at.desc()).limit(limit).offset(offset)
            )
        )
        .scalars()
        .all()
    )
    return HuntListResponse(
        items=[_to_hunt_status_response(row) for row in rows],
        total=total,
    )


@router.post(
    "/trigger",
    response_model=HuntTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger an autonomous job hunt run in the background",
)
async def trigger_hunt(
    background_tasks: BackgroundTasks,
    payload: HuntTriggerRequest | None = None,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
    db_manager: DatabaseManager = Depends(get_database_manager),
    nodes: JobHunterNodes = Depends(get_job_hunter_nodes),
) -> HuntTriggerResponse:
    """Create a HuntRun record and schedule LangGraph execution via BackgroundTasks."""
    requested_queries = (
        payload.queries
        if payload is not None and payload.queries
        else settings.default_search_queries
    )
    cleaned_queries = [q.strip() for q in requested_queries if q.strip()]
    if not cleaned_queries:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one non-empty search query is required.",
        )

    effective_nodes = nodes
    if payload is not None and (
        payload.disallowed_seniorities is not None
        or payload.allowed_onsite_regions is not None
        or payload.min_notify_score is not None
    ):
        override_updates: dict[str, object] = {}
        if payload.disallowed_seniorities is not None:
            override_updates["disallowed_seniorities_raw"] = ",".join(
                payload.disallowed_seniorities
            )
        if payload.allowed_onsite_regions is not None:
            override_updates["allowed_onsite_regions_raw"] = ",".join(
                payload.allowed_onsite_regions
            )
        if payload.min_notify_score is not None:
            override_updates["min_notify_score"] = payload.min_notify_score

        run_settings = settings.model_copy(update=override_updates)
        gemini_service = ResilientGeminiService(settings=run_settings)
        effective_nodes = JobHunterNodes(
            session_factory=db_manager.session_factory,
            llm=gemini_service,
            search_provider=build_search_provider(settings=run_settings),
            rag_service=ProfileRAGService(embedder=gemini_service),
            notifier=build_notifier(settings=run_settings),
            settings=run_settings,
        )

    hunt_run = HuntRun(
        status="queued",
        queries=cleaned_queries,
    )
    session.add(hunt_run)
    await session.commit()
    await session.refresh(hunt_run)

    include_domains = resolve_include_domains(payload.sources if payload is not None else None)

    background_tasks.add_task(
        execute_hunt_run,
        hunt_run.id,
        cleaned_queries,
        db_manager.session_factory,
        effective_nodes,
        include_domains,
    )

    return HuntTriggerResponse(
        run_id=hunt_run.id,
        status=cast(HuntRunStatus, hunt_run.status),
        queries=hunt_run.queries,
    )


@router.get(
    "/{run_id}",
    response_model=HuntStatusResponse,
    summary="Get status and execution metrics of a job hunt run",
)
async def get_hunt_status(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> HuntStatusResponse:
    """Return status and collected/filtered/approved job counts for a specific hunt run."""
    run_row = (
        await session.execute(select(HuntRun).where(HuntRun.id == run_id))
    ).scalar_one_or_none()
    if run_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Hunt run '{run_id}' not found.",
        )

    return _to_hunt_status_response(run_row)


@router.delete(
    "",
    response_model=DeleteResponse,
    summary="Clear all hunt run history records",
)
async def delete_all_hunts(
    session: AsyncSession = Depends(get_session),
) -> DeleteResponse:
    """Delete all hunt_runs history rows (jobs remain unless cleared separately)."""
    total = int((await session.execute(select(func.count(HuntRun.id)))).scalar_one())
    await session.execute(delete(HuntRun))
    await session.commit()
    return DeleteResponse(deleted_count=total)


@router.delete(
    "/{run_id}",
    response_model=DeleteResponse,
    summary="Delete a specific hunt run from history",
)
async def delete_hunt(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> DeleteResponse:
    """Delete a single hunt run record by UUID."""
    run_row = (
        await session.execute(select(HuntRun).where(HuntRun.id == run_id))
    ).scalar_one_or_none()
    if run_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Hunt run '{run_id}' not found.",
        )
    await session.delete(run_row)
    await session.commit()
    return DeleteResponse(deleted_count=1)
