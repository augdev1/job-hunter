"""Decoupled external tools for job search and notifications."""

from src.tools.notifier import (
    LogNotifier,
    NotifierProtocol,
    TelegramNotifier,
    WebhookNotifier,
    build_notifier,
)
from src.tools.search_jobs import (
    JobSearchProvider,
    MockJobSearchProvider,
    SerpApiJobSearchProvider,
    TavilyJobSearchProvider,
    build_search_provider,
    compute_url_hash,
    normalize_url,
)

__all__ = [
    "JobSearchProvider",
    "LogNotifier",
    "MockJobSearchProvider",
    "NotifierProtocol",
    "SerpApiJobSearchProvider",
    "TavilyJobSearchProvider",
    "TelegramNotifier",
    "WebhookNotifier",
    "build_notifier",
    "build_search_provider",
    "compute_url_hash",
    "normalize_url",
]
