"""Decoupled notification service for high-scoring compatible job matches."""

from __future__ import annotations

import logging
from typing import Protocol, runtime_checkable

import httpx

from src.core.config import Settings
from src.schemas.job import MatchResult, ParsedJob

logger = logging.getLogger(__name__)


@runtime_checkable
class NotifierProtocol(Protocol):
    """Protocol for decoupled notification channels (log, webhook, Telegram, email)."""

    async def notify(self, job: ParsedJob, match: MatchResult) -> bool:
        """Deliver a notification for an approved job match. Returns True on success."""
        ...


class LogNotifier:
    """Default notifier that emits structured log messages."""

    async def notify(self, job: ParsedJob, match: MatchResult) -> bool:
        logger.info(
            "JOB_MATCH_NOTIFICATION title=%r company=%r score=%d url=%s",
            job.title,
            job.company,
            match.score,
            str(job.url),
        )
        return True


class WebhookNotifier:
    """Sends JSON payloads to a configured HTTP webhook endpoint."""

    def __init__(self, webhook_url: str, timeout_seconds: float = 10.0) -> None:
        self._webhook_url = webhook_url
        self._timeout = timeout_seconds

    async def notify(self, job: ParsedJob, match: MatchResult) -> bool:
        if not self._webhook_url:
            logger.warning("WebhookNotifier called without NOTIFICATION_WEBHOOK_URL configured.")
            return False

        payload = {
            "title": job.title,
            "company": job.company,
            "url": str(job.url),
            "seniority": job.seniority,
            "work_model": job.work_model,
            "score": match.score,
            "is_compatible": match.is_compatible,
            "matched_skills": match.matched_skills,
            "missing_gaps": match.missing_gaps,
            "resume_highlights": match.resume_highlights,
            "reasoning": match.reasoning,
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(self._webhook_url, json=payload)
            response.raise_for_status()
        return True


class TelegramNotifier:
    """Sends formatted job match alerts via Telegram Bot API."""

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        timeout_seconds: float = 10.0,
    ) -> None:
        self._bot_token = bot_token
        self._chat_id = chat_id
        self._timeout = timeout_seconds

    async def notify(self, job: ParsedJob, match: MatchResult) -> bool:
        if not self._bot_token or not self._chat_id:
            logger.warning("TelegramNotifier missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID.")
            return False

        endpoint = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        skills_text = ", ".join(match.matched_skills) or "N/A"
        gaps_text = ", ".join(match.missing_gaps) or "Nenhum"
        message = (
            f"Nova vaga compativel (Score: {match.score}/100)\n"
            f"Cargo: {job.title}\n"
            f"Empresa: {job.company}\n"
            f"Modelo: {job.work_model} | Senioridade: {job.seniority}\n"
            f"Skills alinhadas: {skills_text}\n"
            f"Gaps: {gaps_text}\n"
            f"Link: {job.url}"
        )
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                endpoint,
                json={"chat_id": self._chat_id, "text": message},
            )
            response.raise_for_status()
        return True


def build_notifier(settings: Settings) -> NotifierProtocol:
    """Instantiate configured NotifierProtocol implementation."""
    if settings.notifier_backend == "webhook":
        return WebhookNotifier(webhook_url=settings.notification_webhook_url)
    if settings.notifier_backend == "telegram":
        return TelegramNotifier(
            bot_token=settings.telegram_bot_token,
            chat_id=settings.telegram_chat_id,
        )
    return LogNotifier()
