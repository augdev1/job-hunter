"""Deterministic LangGraph nodes and zero-token Rule Gatekeeper."""

from __future__ import annotations

import logging
import unicodedata
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.config import Settings
from src.core.llm import StructuredLLMProtocol
from src.graph.rag import ProfileRAGService
from src.models.job import JobPosting
from src.schemas.job import MatchResult, ParsedJob
from src.schemas.state import (
    DiscardedJobRecord,
    EvaluatedJobRecord,
    JobHunterState,
    RawJobPosting,
)
from src.tools.notifier import NotifierProtocol
from src.tools.search_jobs import JobSearchProvider, compute_url_hash, normalize_url

logger = logging.getLogger(__name__)

PARSER_SYSTEM_PROMPT = (
    "Voce e um extrator rigoroso de dados estruturados de vagas de tecnologia. "
    "Extraia exclusivamente informacoes presentes no texto fornecido, sem inventar dados. "
    "Se a senioridade ou modelo de trabalho nao estiver explicito, utilize 'nao_informado'. "
    "Classifique seniority em: estagio, trainee, junior, pleno, senior, nao_informado. "
    "Classifique work_model em: remoto, hibrido, presencial, nao_informado. "
    "Se o texto indicar ha quanto tempo a vaga foi publicada (ex: 'ha 3 dias', '2 months ago', "
    "'ha 4 meses'), preencha posted_days_ago com o numero aproximado de dias; caso contrario null. "
    "Liste em eliminatory_requirements exigencias obrigatorias como anos minimos de experiencia, "
    "stacks obrigatorias ou restricoes geograficas."
)

MATCHER_SYSTEM_PROMPT = (
    "Voce e um avaliador tecnico rigoroso de compatibilidade entre um candidato e uma vaga de TI. "
    "Baseie sua avaliacao EXCLUSIVAMENTE nos trechos recuperados do perfil do candidato. "
    "NUNCA invente experiencias, tecnologias ou anos de atuacao que nao estejam no perfil. "
    "Atencao especial a vagas armadilha: se a vaga se intitula Junior mas exige 3+ ou 5+ anos de "
    "experiencia, ou exige stack eliminatoria ausente no perfil (ex: Java/Spring, .NET, mobile), "
    "marque is_compatible=false e atribua score baixo (abaixo de 45). "
    "Apenas marque is_compatible=true quando o candidato atende aos requisitos essenciais e "
    "eliminatorios da vaga."
)


def _strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower().strip()


@dataclass(frozen=True, slots=True)
class GatekeeperDecision:
    """Deterministic pass/reject outcome from the zero-token Rule Gatekeeper."""

    passed: bool
    reason: str | None = None


class RuleGatekeeper:
    """Pure-Python deterministic filter executed at zero LLM token cost."""

    def __init__(
        self,
        disallowed_seniorities: set[str],
        allowed_onsite_regions: set[str],
        max_job_age_days: int = 60,
    ) -> None:
        self._disallowed_seniorities = {_strip_accents(s) for s in disallowed_seniorities}
        self._allowed_onsite_regions = {_strip_accents(r) for r in allowed_onsite_regions}
        self._max_job_age_days = max_job_age_days

    def evaluate(self, job: ParsedJob) -> GatekeeperDecision:
        """Apply deterministic rules to accept or reject a parsed job posting."""
        if job.posted_days_ago is not None and job.posted_days_ago > self._max_job_age_days:
            return GatekeeperDecision(
                passed=False,
                reason=(
                    f"Vaga expirada: publicada ha {job.posted_days_ago} dias "
                    f"(limite maximo: {self._max_job_age_days} dias)."
                ),
            )

        normalized_seniority = _strip_accents(job.seniority)
        if normalized_seniority in self._disallowed_seniorities:
            return GatekeeperDecision(
                passed=False,
                reason=f"Senioridade descartada pela regra deterministica: {job.seniority}",
            )

        if job.work_model in {"presencial", "hibrido"} and self._allowed_onsite_regions:
            if not job.location:
                return GatekeeperDecision(
                    passed=False,
                    reason=(
                        f"Vaga {job.work_model} sem localizacao informada fora da regiao alvo."
                    ),
                )
            normalized_location = _strip_accents(job.location)
            if not any(region in normalized_location for region in self._allowed_onsite_regions):
                return GatekeeperDecision(
                    passed=False,
                    reason=(
                        f"Vaga {job.work_model} em '{job.location}' fora das regioes permitidas."
                    ),
                )

        return GatekeeperDecision(passed=True, reason=None)


class JobHunterNodes:
    """Container holding all LangGraph node implementations and their injected dependencies."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        llm: StructuredLLMProtocol,
        search_provider: JobSearchProvider,
        rag_service: ProfileRAGService,
        notifier: NotifierProtocol,
        settings: Settings,
    ) -> None:
        self._session_factory = session_factory
        self._llm = llm
        self._search_provider = search_provider
        self._rag_service = rag_service
        self._notifier = notifier
        self._settings = settings
        self._gatekeeper = RuleGatekeeper(
            disallowed_seniorities=settings.disallowed_seniorities,
            allowed_onsite_regions=settings.allowed_onsite_regions,
            max_job_age_days=settings.max_job_age_days,
        )

    async def collector_node(self, state: JobHunterState) -> JobHunterState:
        """Collect raw job postings and deduplicate against batch and PostgreSQL."""
        queries = state.get("queries") or self._settings.default_search_queries
        include_domains = state.get("include_domains")
        raw_jobs = await self._search_provider.search(
            queries,
            include_domains=include_domains,
            max_age_days=self._settings.max_job_age_days,
        )
        collected_count = len(raw_jobs)

        if not raw_jobs:
            return {
                "pending_raw_jobs": [],
                "current_index": 0,
                "collected_count": 0,
                "deduplicated_count": 0,
                "filtered_count": 0,
                "approved_count": 0,
                "notified_count": 0,
                "evaluated_jobs": [],
                "discarded_jobs": [],
            }

        # Deduplicate within the collected batch first.
        seen_batch_hashes: set[str] = set()
        batch_unique: list[tuple[str, RawJobPosting]] = []
        for posting in raw_jobs:
            url_hash = compute_url_hash(posting.url)
            if url_hash not in seen_batch_hashes:
                seen_batch_hashes.add(url_hash)
                batch_unique.append((url_hash, posting))

        # Query PostgreSQL for already processed URL hashes.
        candidate_hashes = [item[0] for item in batch_unique]
        async with self._session_factory() as session:
            existing_result = await session.execute(
                select(JobPosting.url_hash).where(JobPosting.url_hash.in_(candidate_hashes))
            )
            existing_hashes = set(existing_result.scalars().all())

        new_jobs = [
            posting for url_hash, posting in batch_unique if url_hash not in existing_hashes
        ]
        deduplicated_count = collected_count - len(new_jobs)

        logger.info(
            "Collector finished: collected=%d deduplicated=%d queued=%d",
            collected_count,
            deduplicated_count,
            len(new_jobs),
        )
        return {
            "pending_raw_jobs": new_jobs,
            "current_index": 0,
            "collected_count": collected_count,
            "deduplicated_count": deduplicated_count,
            "filtered_count": 0,
            "approved_count": 0,
            "notified_count": 0,
            "evaluated_jobs": [],
            "discarded_jobs": [],
        }

    async def parser_node(self, state: JobHunterState) -> JobHunterState:
        """Extract structured ParsedJob using Gemini structured output with safe error routing."""
        pending = state.get("pending_raw_jobs", [])
        idx = state.get("current_index", 0)
        raw_job = pending[idx]

        if len(raw_job.content.strip()) < 20:
            return {
                "current_raw_job": raw_job,
                "current_parsed_job": None,
                "current_match_result": None,
                "current_error": "Conteudo da vaga insuficiente ou invalido para extracao.",
                "current_discard_stage": "parser",
            }

        prompt = (
            f"URL da vaga: {raw_job.url}\n"
            f"Titulo sugerido: {raw_job.title_hint or 'Nao informado'}\n"
            f"Empresa sugerida: {raw_job.company_hint or 'Nao informada'}\n"
            f"Localizacao sugerida: {raw_job.location_hint or 'Nao informada'}\n\n"
            f"Texto completo da vaga:\n{raw_job.content}"
        )

        try:
            parsed = await self._llm.invoke_structured(
                prompt=prompt,
                schema=ParsedJob,
                system_prompt=PARSER_SYSTEM_PROMPT,
            )
            return {
                "current_raw_job": raw_job,
                "current_parsed_job": parsed,
                "current_match_result": None,
                "current_error": None,
                "current_discard_stage": None,
            }
        except Exception as exc:
            logger.warning("Parser node failed for url=%s error=%s", raw_job.url, exc)
            return {
                "current_raw_job": raw_job,
                "current_parsed_job": None,
                "current_match_result": None,
                "current_error": f"Falha de parsing estruturado: {exc}",
                "current_discard_stage": "parser",
            }

    async def rule_gatekeeper_node(self, state: JobHunterState) -> JobHunterState:
        """Apply pure-Python deterministic filter rules with zero token cost."""
        parsed_job = state.get("current_parsed_job")
        if parsed_job is None:
            return {
                "current_error": "ParsedJob ausente no Rule Gatekeeper.",
                "current_discard_stage": "gatekeeper",
            }

        decision = self._gatekeeper.evaluate(parsed_job)
        if not decision.passed:
            return {
                "current_error": decision.reason,
                "current_discard_stage": "gatekeeper",
            }

        return {
            "current_error": None,
            "current_discard_stage": None,
        }

    async def rag_matcher_node(self, state: JobHunterState) -> JobHunterState:
        """Query candidate profile via pgvector hybrid RAG and produce validated MatchResult."""
        parsed_job = state.get("current_parsed_job")
        raw_job = state.get("current_raw_job")
        if parsed_job is None:
            return {
                "current_match_result": None,
                "current_error": "ParsedJob ausente no RAG Matcher.",
                "current_discard_stage": "matcher",
            }

        rag_query = " ".join(
            [
                parsed_job.title,
                parsed_job.seniority,
                parsed_job.work_model,
                *parsed_job.required_skills,
                *parsed_job.eliminatory_requirements,
            ]
        ).strip()

        async with self._session_factory() as session:
            profile_chunks = await self._rag_service.hybrid_search(
                session=session,
                query=rag_query,
                top_k=4,
            )
            if not profile_chunks:
                docs_dir = Path(self._settings.profile_docs_dir)
                ingested = await self._rag_service.ingest_directory(
                    session=session, docs_dir=docs_dir
                )
                if ingested > 0:
                    profile_chunks = await self._rag_service.hybrid_search(
                        session=session,
                        query=rag_query,
                        top_k=4,
                    )

        profile_context = (
            "\n\n---\n\n".join(profile_chunks)
            if profile_chunks
            else "Nenhum documento de perfil encontrado no banco vetorial."
        )

        eliminatory_text = ", ".join(parsed_job.eliminatory_requirements) or "Nenhum"
        raw_snippet = raw_job.content[:3000] if raw_job is not None else ""
        prompt = (
            "## Contexto Recuperado do Perfil do Candidato (RAG)\n"
            f"{profile_context}\n\n"
            "## Dados Estruturados da Vaga\n"
            f"Titulo: {parsed_job.title}\n"
            f"Empresa: {parsed_job.company}\n"
            f"Senioridade: {parsed_job.seniority}\n"
            f"Modelo de trabalho: {parsed_job.work_model}\n"
            f"Localizacao: {parsed_job.location or 'Nao informada'}\n"
            f"Skills requeridas: {', '.join(parsed_job.required_skills) or 'Nenhuma'}\n"
            f"Requisitos eliminatorios: {eliminatory_text}\n\n"
            "## Descricao Original da Vaga\n"
            f"{raw_snippet}\n\n"
            "Avalie a aderencia do candidato a esta vaga retornando score (0-100), "
            "is_compatible, matched_skills, missing_gaps, resume_highlights e reasoning."
        )

        try:
            match_result = await self._llm.invoke_structured(
                prompt=prompt,
                schema=MatchResult,
                system_prompt=MATCHER_SYSTEM_PROMPT,
            )
            return {
                "current_match_result": match_result,
                "current_error": None,
                "current_discard_stage": None,
            }
        except Exception as exc:
            logger.warning("RAG Matcher failed for url=%s error=%s", parsed_job.url, exc)
            return {
                "current_match_result": None,
                "current_error": f"Falha na avaliacao RAG: {exc}",
                "current_discard_stage": "matcher",
            }

    async def persistence_notifier_node(self, state: JobHunterState) -> JobHunterState:
        """Persist evaluated job to PostgreSQL and trigger notifier for high-scoring matches."""
        parsed_job = state.get("current_parsed_job")
        match_result = state.get("current_match_result")
        raw_job = state.get("current_raw_job")
        current_index = state.get("current_index", 0)

        if parsed_job is None or match_result is None:
            return {"current_index": current_index + 1}

        canonical_url = normalize_url(str(parsed_job.url))
        url_hash = compute_url_hash(canonical_url)
        run_id_str = state.get("run_id")
        run_uuid = uuid.UUID(run_id_str) if run_id_str else None

        should_notify = (
            match_result.score >= self._settings.min_notify_score and match_result.is_compatible
        )
        notified = False
        if should_notify:
            try:
                notified = await self._notifier.notify(parsed_job, match_result)
            except Exception as exc:
                logger.error("Notification delivery failed for url=%s: %s", canonical_url, exc)
                notified = False

        async with self._session_factory() as session:
            existing = (
                await session.execute(select(JobPosting).where(JobPosting.url_hash == url_hash))
            ).scalar_one_or_none()

            if existing is None:
                job_row = JobPosting(
                    run_id=run_uuid,
                    url=canonical_url,
                    url_hash=url_hash,
                    title=parsed_job.title,
                    company=parsed_job.company,
                    seniority=parsed_job.seniority,
                    work_model=parsed_job.work_model,
                    location=parsed_job.location,
                    required_skills=parsed_job.required_skills,
                    eliminatory_requirements=parsed_job.eliminatory_requirements,
                    raw_description=raw_job.content if raw_job is not None else "",
                    score=match_result.score,
                    is_compatible=match_result.is_compatible,
                    matched_skills=match_result.matched_skills,
                    missing_gaps=match_result.missing_gaps,
                    resume_highlights=match_result.resume_highlights,
                    reasoning=match_result.reasoning,
                    application_status="new",
                    notified=notified,
                )
                session.add(job_row)
                await session.commit()
                await session.refresh(job_row)
                persisted_id = job_row.id
            else:
                persisted_id = existing.id

        evaluated_jobs = list(state.get("evaluated_jobs", []))
        evaluated_jobs.append(
            EvaluatedJobRecord(
                job_id=persisted_id,
                parsed_job=parsed_job,
                match_result=match_result,
                notified=notified,
            )
        )

        approved_count = state.get("approved_count", 0) + (1 if should_notify else 0)
        notified_count = state.get("notified_count", 0) + (1 if notified else 0)

        return {
            "current_index": current_index + 1,
            "current_raw_job": None,
            "current_parsed_job": None,
            "current_match_result": None,
            "current_error": None,
            "current_discard_stage": None,
            "approved_count": approved_count,
            "notified_count": notified_count,
            "evaluated_jobs": evaluated_jobs,
        }

    async def discard_node(self, state: JobHunterState) -> JobHunterState:
        """Log and record discarded jobs without interrupting the remaining batch."""
        raw_job = state.get("current_raw_job")
        parsed_job = state.get("current_parsed_job")
        stage = state.get("current_discard_stage") or "parser"
        reason = state.get("current_error") or "Descartada sem motivo especificado."
        current_index = state.get("current_index", 0)

        url = (
            raw_job.url
            if raw_job is not None
            else (str(parsed_job.url) if parsed_job is not None else "unknown")
        )
        logger.info("Discarding job url=%s stage=%s reason=%s", url, stage, reason)

        discarded_jobs = list(state.get("discarded_jobs", []))
        discarded_jobs.append(DiscardedJobRecord(url=url, stage=stage, reason=reason))

        return {
            "current_index": current_index + 1,
            "current_raw_job": None,
            "current_parsed_job": None,
            "current_match_result": None,
            "current_error": None,
            "current_discard_stage": None,
            "filtered_count": state.get("filtered_count", 0) + 1,
            "discarded_jobs": discarded_jobs,
        }
