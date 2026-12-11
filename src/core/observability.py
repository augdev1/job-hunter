"""Configurable observability setup for LangSmith and Arize Phoenix."""

from __future__ import annotations

import logging
import os

from src.core.config import Settings

logger = logging.getLogger(__name__)


def configure_observability(settings: Settings) -> None:
    """Configure tracing backend based on environment variables."""
    provider = settings.observability_provider

    if provider == "langsmith" or settings.langchain_tracing_v2:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project
        if settings.langchain_api_key:
            os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
        logger.info(
            "Observability configured for LangSmith project=%s",
            settings.langchain_project,
        )
        return

    if provider == "phoenix":
        try:
            from openinference.instrumentation.langchain import LangChainInstrumentor
            from phoenix.otel import register

            tracer_provider = register(
                project_name=settings.langchain_project,
                endpoint=settings.phoenix_collector_endpoint,
            )
            LangChainInstrumentor().instrument(tracer_provider=tracer_provider)
            logger.info(
                "Observability configured for Arize Phoenix endpoint=%s",
                settings.phoenix_collector_endpoint,
            )
        except ImportError:
            logger.warning(
                "Arize Phoenix packages are not installed. "
                "Install optional extra 'observability' to enable Phoenix tracing."
            )
        return

    logger.info("Observability provider disabled (OBSERVABILITY_PROVIDER=none).")
