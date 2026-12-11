"""Versioned API v1 root router."""

from __future__ import annotations

from fastapi import APIRouter

from src.api.v1.hunts import router as hunts_router
from src.api.v1.jobs import router as jobs_router
from src.api.v1.observability import router as observability_router
from src.api.v1.profile import router as profile_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(hunts_router)
api_v1_router.include_router(jobs_router)
api_v1_router.include_router(profile_router)
api_v1_router.include_router(observability_router)
