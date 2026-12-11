"""Pydantic v2 data contracts and LangGraph state schemas."""

from src.schemas.job import (
    ApplicationStatus,
    HealthResponse,
    HuntRunStatus,
    HuntStatusResponse,
    HuntTriggerRequest,
    HuntTriggerResponse,
    JobDetailResponse,
    JobListResponse,
    JobStatusUpdateRequest,
    JobStatusUpdateResponse,
    JobSummaryResponse,
    MatchResult,
    ParsedJob,
    SeniorityLevel,
    WorkModel,
)
from src.schemas.state import (
    DiscardedJobRecord,
    EvaluatedJobRecord,
    JobHunterState,
    RawJobPosting,
)

__all__ = [
    "ApplicationStatus",
    "DiscardedJobRecord",
    "EvaluatedJobRecord",
    "HealthResponse",
    "HuntRunStatus",
    "HuntStatusResponse",
    "HuntTriggerRequest",
    "HuntTriggerResponse",
    "JobDetailResponse",
    "JobHunterState",
    "JobListResponse",
    "JobStatusUpdateRequest",
    "JobStatusUpdateResponse",
    "JobSummaryResponse",
    "MatchResult",
    "ParsedJob",
    "RawJobPosting",
    "SeniorityLevel",
    "WorkModel",
]
