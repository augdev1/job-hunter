"""Unit tests for URL deduplication, RAG utilities, and LLM retry classification."""

from __future__ import annotations

import httpx
import pytest
from src.core.llm import is_retryable_llm_error
from src.graph.rag import chunk_text, reciprocal_rank_fusion
from src.tools.search_jobs import (
    compute_url_hash,
    estimate_posted_days_ago,
    normalize_url,
    resolve_include_domains,
)


@pytest.mark.unit
def test_url_normalization_and_hash_deduplication() -> None:
    url_a = "HTTPS://Jobs.Example.com/vagas/123/?utm_source=linkedin&b=2&a=1#apply"
    url_b = "https://jobs.example.com/vagas/123?a=1&b=2&utm_campaign=daily"

    assert normalize_url(url_a) == normalize_url(url_b)
    assert compute_url_hash(url_a) == compute_url_hash(url_b)

    url_c = "https://jobs.example.com/vagas/456"
    assert compute_url_hash(url_a) != compute_url_hash(url_c)


@pytest.mark.unit
def test_chunk_text_splits_long_documents() -> None:
    paragraph = "Python FastAPI pgvector LangGraph. " * 15
    document = f"{paragraph}\n\n{paragraph}\n\n{paragraph}"
    chunks = chunk_text(document, max_chars=400, overlap_chars=50)

    assert len(chunks) >= 2
    assert all(len(c) > 0 for c in chunks)


@pytest.mark.unit
def test_reciprocal_rank_fusion_prioritizes_consensus_items() -> None:
    semantic = ["doc_a", "doc_b", "doc_c"]
    keyword = ["doc_b", "doc_d", "doc_a"]

    fused = reciprocal_rank_fusion([semantic, keyword], k=60, top_n=2)
    assert set(fused) == {"doc_a", "doc_b"}
    assert fused[0] == "doc_b"


@pytest.mark.unit
def test_is_retryable_llm_error_detection() -> None:
    request = httpx.Request("POST", "https://generativelanguage.googleapis.com")
    err_429 = httpx.HTTPStatusError(
        "Rate limit",
        request=request,
        response=httpx.Response(429, request=request),
    )
    err_503 = httpx.HTTPStatusError(
        "Unavailable",
        request=request,
        response=httpx.Response(503, request=request),
    )
    err_400 = httpx.HTTPStatusError(
        "Bad request",
        request=request,
        response=httpx.Response(400, request=request),
    )

    assert is_retryable_llm_error(err_429) is True
    assert is_retryable_llm_error(err_503) is True
    assert is_retryable_llm_error(RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded")) is True
    assert is_retryable_llm_error(TimeoutError("request timed out")) is True
    assert is_retryable_llm_error(err_400) is False
    assert is_retryable_llm_error(ValueError("invalid schema")) is False


@pytest.mark.unit
def test_resolve_include_domains_for_linkedin_and_all() -> None:
    assert resolve_include_domains(None) is None
    assert resolve_include_domains(["all"]) is None
    assert resolve_include_domains(["linkedin"]) == ["linkedin.com", "br.linkedin.com"]
    assert resolve_include_domains(["linkedin", "gupy"]) == [
        "linkedin.com",
        "br.linkedin.com",
        "gupy.io",
    ]


@pytest.mark.unit
def test_estimate_posted_days_ago_parses_pt_and_en_dates() -> None:
    assert estimate_posted_days_ago("hoje") == 0
    assert estimate_posted_days_ago("3 days ago") == 3
    assert estimate_posted_days_ago("ha 2 semanas") == 14
    assert estimate_posted_days_ago("2 months ago") == 60
    assert estimate_posted_days_ago("ha 3 meses") == 90
    assert estimate_posted_days_ago("1 year ago") == 365
    assert estimate_posted_days_ago(None) is None
