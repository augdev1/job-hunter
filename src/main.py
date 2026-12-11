"""FastAPI application factory, lifecycle hooks, CORS, and healthcheck endpoint."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from src.api.deps import get_database_manager
from src.api.v1.router import api_v1_router
from src.core.config import Settings, get_settings
from src.core.database import DatabaseManager, get_db_manager
from src.core.observability import configure_observability
from src.schemas.job import HealthResponse

APP_VERSION = "0.1.0"


def _configure_logging(log_level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    _configure_logging(resolved_settings.log_level)
    configure_observability(resolved_settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
        db_manager = get_db_manager(resolved_settings)
        yield
        await db_manager.close()

    application = FastAPI(
        title="Job Hunter Agent API",
        version=APP_VERSION,
        description=(
            "Autonomous Job Hunter Agent backend powered by FastAPI, LangGraph, "
            "Google Gemini, and PostgreSQL with pgvector."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get(
        "/health",
        response_model=HealthResponse,
        tags=["System"],
        summary="Verify API availability and PostgreSQL connectivity",
    )
    async def healthcheck(
        response: Response,
        db_manager: DatabaseManager = Depends(get_database_manager),
    ) -> HealthResponse:
        db_ok = await db_manager.check_health()
        if not db_ok:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return HealthResponse(
                status="degraded",
                database="disconnected",
                version=APP_VERSION,
            )
        return HealthResponse(
            status="ok",
            database="connected",
            version=APP_VERSION,
        )

    application.include_router(api_v1_router)
    return application


app = create_app()
