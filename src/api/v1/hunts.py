"""Hunt execution endpoints (/api/v1/hunts)."""

from __future__ import annotations

import uuid
from typing import cast

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import (
    get_app_settings,
    get_database_manager,
    get_job_hunter_nodes,
    get_session,
)
from src.core.config import Settings
from src.core.database import DatabaseManager
from src.graph.nodes import JobHunterNodes
from src.graph.workflow import execute_hunt_run
from src.models.job import HuntRun
from src.schemas.job import (
    HuntRunStatus,
    HuntStatusResponse,
    HuntTriggerRequest,
    HuntTriggerResponse,
)

router = APIRouter(prefix="/hunts", tags=["Hunts"])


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

    hunt_run = HuntRun(
        status="queued",
        queries=cleaned_queries,
    )
    session.add(hunt_run)
    await session.commit()
    await session.refresh(hunt_run)

    background_tasks.add_task(
        execute_hunt_run,
        hunt_run.id,
        cleaned_queries,
        db_manager.session_factory,
        nodes,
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

    return HuntStatusResponse(
        run_id=run_row.id,
        status=cast(HuntRunStatus, run_row.status),
        queries=run_row.queries,
        collected_count=run_row.collected_count,
        deduplicated_count=run_row.deduplicated_count,
        filtered_count=run_row.filtered_count,
        approved_count=run_row.approved_count,
        notified_count=run_row.notified_count,
        error_message=run_row.error_message,
        created_at=run_row.created_at,
        started_at=run_row.started_at,
        completed_at=run_row.completed_at,
    )
