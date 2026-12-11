"""Resilient Google Gemini LLM and embedding client with concurrency and retry controls."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Protocol, TypeVar, runtime_checkable

import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import BaseModel
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
    wait_random,
)

from src.core.config import Settings

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
_RETRYABLE_MARKERS = (
    "429",
    "503",
    "resource_exhausted",
    "resourceexhausted",
    "rate limit",
    "too many requests",
    "service unavailable",
    "unavailable",
    "deadline exceeded",
)


def is_retryable_llm_error(exc: BaseException) -> bool:
    """Determine if an LLM/API error is transient (HTTP 429/503 or rate limit)."""
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException)):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS_CODES

    status_code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if isinstance(status_code, int) and status_code in _RETRYABLE_STATUS_CODES:
        return True

    message = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in message for marker in _RETRYABLE_MARKERS)


def _log_retry_attempt(retry_state: RetryCallState) -> None:
    """Log retry attempts without leaking sensitive payloads."""
    outcome = retry_state.outcome
    exc = outcome.exception() if outcome is not None else None
    sleep = retry_state.next_action.sleep if retry_state.next_action is not None else 0.0
    logger.warning(
        "Transient LLM error on attempt %d (%s). Retrying in %.2fs.",
        retry_state.attempt_number,
        type(exc).__name__ if exc is not None else "UnknownError",
        sleep,
    )


@runtime_checkable
class StructuredLLMProtocol(Protocol):
    """Protocol for structured-output LLM invocation."""

    async def invoke_structured(
        self,
        prompt: str,
        schema: type[SchemaT],
        system_prompt: str | None = None,
    ) -> SchemaT:
        """Invoke LLM and return a strictly validated Pydantic model instance."""
        ...


@runtime_checkable
class EmbeddingProtocol(Protocol):
    """Protocol for text embedding generation."""

    async def embed_text(self, text: str) -> list[float]:
        """Generate a dense embedding vector for a single query string."""
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate dense embedding vectors for a batch of document texts."""
        ...


class ResilientGeminiService:
    """Google Gemini wrapper enforcing asyncio.Semaphore concurrency and exponential backoff."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrency)
        self._chat_model: ChatGoogleGenerativeAI | None = None
        self._embeddings_model: GoogleGenerativeAIEmbeddings | None = None

    @property
    def semaphore(self) -> asyncio.Semaphore:
        """Expose concurrency semaphore for inspection and testing."""
        return self._semaphore

    def _get_chat_model(self) -> ChatGoogleGenerativeAI:
        if self._chat_model is None:
            if not self._settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY must be configured to invoke Gemini.")
            self._chat_model = ChatGoogleGenerativeAI(
                model=self._settings.gemini_model,
                google_api_key=self._settings.gemini_api_key,
                temperature=self._settings.llm_temperature,
                max_retries=0,
            )
        return self._chat_model

    def _get_embeddings_model(self) -> GoogleGenerativeAIEmbeddings:
        if self._embeddings_model is None:
            if not self._settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY must be configured to generate embeddings.")
            self._embeddings_model = GoogleGenerativeAIEmbeddings(
                model=self._settings.gemini_embedding_model,
                google_api_key=self._settings.gemini_api_key,
            )
        return self._embeddings_model

    def _build_retrying(self) -> AsyncRetrying:
        return AsyncRetrying(
            stop=stop_after_attempt(self._settings.llm_max_retries),
            wait=wait_exponential(
                multiplier=1.0,
                min=self._settings.llm_retry_min_seconds,
                max=self._settings.llm_retry_max_seconds,
            )
            + wait_random(0.0, 1.0),
            retry=retry_if_exception(is_retryable_llm_error),
            before_sleep=_log_retry_attempt,
            reraise=True,
        )

    async def invoke_structured(
        self,
        prompt: str,
        schema: type[SchemaT],
        system_prompt: str | None = None,
    ) -> SchemaT:
        """Call Gemini with structured output under semaphore and retry protection."""
        messages: list[SystemMessage | HumanMessage] = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        structured_runnable: Any = self._get_chat_model().with_structured_output(schema)

        async for attempt in self._build_retrying():
            with attempt:
                async with self._semaphore:
                    result = await structured_runnable.ainvoke(messages)
                if isinstance(result, schema):
                    return result
                if isinstance(result, dict):
                    return schema.model_validate(result)
                raise TypeError(
                    f"Structured output expected {schema.__name__}, "
                    f"received {type(result).__name__}"
                )

        raise RuntimeError("Retry loop exited unexpectedly without result.")

    async def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single query text with semaphore and backoff."""
        embeddings = self._get_embeddings_model()
        async for attempt in self._build_retrying():
            with attempt:
                async with self._semaphore:
                    vector: list[float] = await embeddings.aembed_query(
                        text,
                        output_dimensionality=self._settings.embedding_dimension,
                    )
                return vector

        raise RuntimeError("Retry loop exited unexpectedly during embed_text.")

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple document texts with semaphore and backoff."""
        if not texts:
            return []
        embeddings = self._get_embeddings_model()
        async for attempt in self._build_retrying():
            with attempt:
                async with self._semaphore:
                    vectors: list[list[float]] = await embeddings.aembed_documents(
                        texts,
                        output_dimensionality=self._settings.embedding_dimension,
                    )
                return vectors

        raise RuntimeError("Retry loop exited unexpectedly during embed_documents.")
