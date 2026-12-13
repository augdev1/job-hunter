"""Decoupled job search providers (Tavily, SerpApi, Mock) and URL deduplication helpers."""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from src.core.config import Settings
from src.schemas.state import RawJobPosting

logger = logging.getLogger(__name__)

_TRACKING_QUERY_PREFIXES = ("utm_", "ref", "fbclid", "gclid", "trk", "tracking")


def normalize_url(url: str) -> str:
    """Canonicalize a job URL by stripping fragments and tracking query parameters."""
    stripped = url.strip()
    parts = urlsplit(stripped)
    scheme = parts.scheme.lower() or "https"
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if not any(k.lower().startswith(prefix) for prefix in _TRACKING_QUERY_PREFIXES)
    ]
    filtered_query.sort()
    query = urlencode(filtered_query)
    return urlunsplit((scheme, netloc, path, query, ""))


def compute_url_hash(url: str) -> str:
    """Compute a deterministic SHA-256 hash of a normalized URL for deduplication."""
    canonical = normalize_url(url)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


SOURCE_DOMAIN_MAP: dict[str, list[str]] = {
    "linkedin": ["br.linkedin.com", "linkedin.com"],
    "gupy": ["gupy.io"],
    "indeed": ["br.indeed.com", "indeed.com"],
    "greenhouse": ["boards.greenhouse.io", "jobs.lever.co", "jobs.ashbyhq.com"],
}


def resolve_include_domains(sources: Sequence[str] | None) -> list[str] | None:
    """Resolve user-selected source names into deduplicated domain filters."""
    if not sources:
        return None
    normalized = [s.strip().lower() for s in sources if s.strip()]
    if not normalized or "all" in normalized:
        return None
    domains: list[str] = []
    for source in normalized:
        for domain in SOURCE_DOMAIN_MAP.get(source, []):
            if domain not in domains:
                domains.append(domain)
    return domains or None


def estimate_posted_days_ago(posted_at: str | None) -> int | None:
    """Parse relative job posting dates (PT/EN) into an approximate age in days."""
    if not posted_at:
        return None
    text = posted_at.strip().lower()
    if any(tok in text for tok in ("hoje", "today", "just posted", "agora", "hour", "hora")):
        return 0
    if "ontem" in text or "yesterday" in text:
        return 1

    match = re.search(r"(\d+)\s*\+?\s*(dia|day|semana|week|mes|mês|meses|month|ano|year)", text)
    if not match:
        return None
    qty = int(match.group(1))
    unit = match.group(2)
    if unit.startswith(("dia", "day")):
        return qty
    if unit.startswith(("semana", "week")):
        return qty * 7
    if unit.startswith(("mes", "mês", "month")):
        return qty * 30
    if unit.startswith(("ano", "year")):
        return qty * 365
    return None


@runtime_checkable
class JobSearchProvider(Protocol):
    """Protocol for decoupled job search API providers."""

    async def search(
        self,
        queries: list[str],
        max_results_per_query: int = 5,
        include_domains: list[str] | None = None,
        max_age_days: int = 60,
    ) -> list[RawJobPosting]:
        """Execute search queries and return raw job postings."""
        ...


class TavilyJobSearchProvider:
    """Job search provider backed by Tavily Search API."""

    _ENDPOINT = "https://api.tavily.com/search"

    def __init__(self, api_key: str, timeout_seconds: float = 20.0) -> None:
        self._api_key = api_key
        self._timeout = timeout_seconds

    async def search(
        self,
        queries: list[str],
        max_results_per_query: int = 5,
        include_domains: list[str] | None = None,
        max_age_days: int = 60,
    ) -> list[RawJobPosting]:
        if not self._api_key:
            raise ValueError("TAVILY_API_KEY must be configured when SEARCH_PROVIDER=tavily.")

        results: list[RawJobPosting] = []
        linkedin_selected = bool(
            include_domains and any("linkedin.com" in dom for dom in include_domains)
        )
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for query in queries:
                effective_query = query
                if linkedin_selected and "jobs/view" not in query.lower():
                    effective_query = f"{query} Brasil" if "brasil" not in query.lower() else query

                payload: dict[str, Any] = {
                    "api_key": self._api_key,
                    "query": effective_query,
                    "search_depth": "advanced",
                    "max_results": max_results_per_query,
                    "include_raw_content": not linkedin_selected,
                    "days": max_age_days,
                }
                if include_domains:
                    payload["include_domains"] = include_domains
                response = await client.post(self._ENDPOINT, json=payload)
                response.raise_for_status()
                data: dict[str, Any] = response.json()
                for item in data.get("results", []):
                    url = str(item.get("url", "")).strip()
                    is_linkedin_url = "linkedin.com" in url.lower()
                    # LinkedIn raw_content contains ~15KB of login-wall chrome; prefer clean content
                    if is_linkedin_url:
                        content = str(item.get("content") or item.get("raw_content") or "").strip()
                    else:
                        content = str(item.get("raw_content") or item.get("content") or "").strip()
                    if not url or not content:
                        continue
                    results.append(
                        RawJobPosting(
                            url=url,
                            title_hint=str(item.get("title", "")).strip(),
                            content=content,
                            source="tavily",
                        )
                    )
        logger.info(
            "Tavily collected %d raw job postings across %d queries.", len(results), len(queries)
        )
        return results


class SerpApiJobSearchProvider:
    """Job search provider backed by SerpApi Google Jobs engine."""

    _ENDPOINT = "https://serpapi.com/search.json"

    def __init__(self, api_key: str, timeout_seconds: float = 20.0) -> None:
        self._api_key = api_key
        self._timeout = timeout_seconds

    @staticmethod
    def _clean_google_jobs_query(query: str) -> str:
        """Strip web-only filler words like 'vaga'/'vagas' that reduce Google Jobs matches."""
        cleaned = re.sub(r"\bvagas?\b", "", query, flags=re.IGNORECASE)
        return " ".join(cleaned.split())

    async def _fetch_google_jobs(
        self,
        client: httpx.AsyncClient,
        query: str,
        max_results: int,
    ) -> list[dict[str, Any]]:
        params: dict[str, str | int] = {
            "engine": "google_jobs",
            "q": query,
            "hl": "pt",
            "gl": "br",
            "api_key": self._api_key,
        }
        response = await client.get(self._ENDPOINT, params=params)
        if response.status_code >= 400:
            detail = ""
            try:
                detail = str(response.json().get("error", ""))
            except Exception:
                detail = response.reason_phrase
            raise RuntimeError(
                f"SerpApi HTTP {response.status_code}: {detail or response.reason_phrase}"
            )
        data: dict[str, Any] = response.json()
        raw_list = data.get("jobs_results", [])
        if not isinstance(raw_list, list):
            return []
        return [item for item in raw_list[:max_results] if isinstance(item, dict)]

    async def search(
        self,
        queries: list[str],
        max_results_per_query: int = 5,
        include_domains: list[str] | None = None,
        max_age_days: int = 60,
    ) -> list[RawJobPosting]:
        if not self._api_key:
            raise ValueError("SERPAPI_API_KEY must be configured when SEARCH_PROVIDER=serpapi.")

        results: list[RawJobPosting] = []
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for query in queries:
                cleaned_q = self._clean_google_jobs_query(query) or query
                jobs_list = await self._fetch_google_jobs(client, cleaned_q, max_results_per_query)
                if not jobs_list and len(cleaned_q.split()) > 4:
                    short_q = " ".join(cleaned_q.split()[:4])
                    jobs_list = await self._fetch_google_jobs(
                        client, short_q, max_results_per_query
                    )

                for item in jobs_list:
                    detected = item.get("detected_extensions") or {}
                    posted_at = (
                        str(detected.get("posted_at", "")).strip()
                        if isinstance(detected, dict)
                        else ""
                    )
                    age_days = estimate_posted_days_ago(posted_at)
                    if age_days is not None and age_days > max_age_days:
                        continue

                    apply_options = item.get("apply_options") or []
                    candidate_urls: list[str] = []
                    if isinstance(apply_options, list):
                        for opt in apply_options:
                            if isinstance(opt, dict):
                                link = str(opt.get("link", "")).strip()
                                if link:
                                    candidate_urls.append(link)
                    related = item.get("related_links") or [{}]
                    fallback_url = str(item.get("share_link") or related[0].get("link", "")).strip()
                    if fallback_url:
                        candidate_urls.append(fallback_url)

                    url = ""
                    if include_domains:
                        for cand in candidate_urls:
                            if any(dom in cand.lower() for dom in include_domains):
                                url = cand
                                break
                    elif candidate_urls:
                        url = candidate_urls[0]

                    description = str(item.get("description", "")).strip()
                    if not url or not description:
                        continue
                    title = str(item.get("title", "")).strip()
                    company = str(item.get("company_name", "")).strip()
                    location = str(item.get("location", "")).strip() or None
                    location_label = location or "Nao informada"
                    posted_label = posted_at or "Nao informada"
                    combined_content = (
                        f"Titulo: {title}\nEmpresa: {company}\n"
                        f"Localizacao: {location_label}\n"
                        f"Publicado ha: {posted_label}\n\n"
                        f"{description}"
                    )
                    results.append(
                        RawJobPosting(
                            url=url,
                            title_hint=title,
                            company_hint=company,
                            location_hint=location,
                            content=combined_content,
                            source="serpapi",
                        )
                    )
        logger.info(
            "SerpApi collected %d raw job postings across %d queries.", len(results), len(queries)
        )
        return results


class MockJobSearchProvider:
    """In-memory search provider for local development and tests."""

    def __init__(self, postings: list[RawJobPosting] | None = None) -> None:
        self._postings = postings or []

    async def search(
        self,
        queries: list[str],
        max_results_per_query: int = 5,
        include_domains: list[str] | None = None,
        max_age_days: int = 60,
    ) -> list[RawJobPosting]:
        del queries, max_results_per_query, include_domains, max_age_days
        return list(self._postings)


class FallbackJobSearchProvider:
    """Wraps a primary search provider and falls back to a secondary provider on failure."""

    def __init__(self, primary: JobSearchProvider, fallback: JobSearchProvider) -> None:
        self._primary = primary
        self._fallback = fallback

    async def search(
        self,
        queries: list[str],
        max_results_per_query: int = 5,
        include_domains: list[str] | None = None,
        max_age_days: int = 60,
    ) -> list[RawJobPosting]:
        # When explicit domain filters (e.g. LinkedIn) are requested and fallback is Tavily,
        # prefer Tavily first because it natively filters include_domains reliably.
        first = self._primary
        second = self._fallback
        if include_domains and isinstance(self._fallback, TavilyJobSearchProvider):
            first = self._fallback
            second = self._primary

        try:
            results = await first.search(
                queries,
                max_results_per_query=max_results_per_query,
                include_domains=include_domains,
                max_age_days=max_age_days,
            )
            if results:
                return results
            logger.info(
                "Primary search provider returned 0 results; falling back to secondary provider."
            )
        except Exception as exc:
            logger.warning(
                "Primary search provider failed (%s); falling back to secondary provider.",
                exc,
            )
        return await second.search(
            queries,
            max_results_per_query=max_results_per_query,
            include_domains=include_domains,
            max_age_days=max_age_days,
        )


def build_search_provider(settings: Settings) -> JobSearchProvider:
    """Instantiate configured JobSearchProvider with automatic fallback when available."""
    has_tavily = bool(
        settings.tavily_api_key.strip() and settings.tavily_api_key != "your-tavily-api-key-here"
    )
    has_serpapi = bool(
        settings.serpapi_api_key.strip() and settings.serpapi_api_key != "your-serpapi-api-key-here"
    )

    if settings.search_provider == "serpapi":
        primary = SerpApiJobSearchProvider(api_key=settings.serpapi_api_key)
        if has_tavily:
            return FallbackJobSearchProvider(
                primary=primary,
                fallback=TavilyJobSearchProvider(api_key=settings.tavily_api_key),
            )
        return primary

    if settings.search_provider == "tavily":
        primary_tavily = TavilyJobSearchProvider(api_key=settings.tavily_api_key)
        if has_serpapi:
            return FallbackJobSearchProvider(
                primary=primary_tavily,
                fallback=SerpApiJobSearchProvider(api_key=settings.serpapi_api_key),
            )
        return primary_tavily

    return MockJobSearchProvider()
