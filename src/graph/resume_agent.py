"""Dedicated LangGraph Resume Agent for ATS-optimized, zero-hallucination tailored resumes."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.config import Settings
from src.core.llm import ResilientGeminiService, StructuredLLMProtocol
from src.graph.rag import ProfileRAGService
from src.schemas.resume import TailoredResume

logger = logging.getLogger(__name__)

RESUME_WRITER_SYSTEM_PROMPT = (
    "Voce e um Engenheiro de Carreira e Especialista em Sistemas ATS (Applicant Tracking Systems) "
    "para vagas de Engenharia de IA e Tecnologia. Sua missao e gerar um curriculo altamente "
    "otimizado para ATS e recrutadores tecnicos, adaptado exatamente a vaga alvo.\n\n"
    "REGRAS OBRIGATORIAS (NAO VIOLAVEIS):\n"
    "1. ZERO ALUCINACOES: Utilize EXCLUSIVAMENTE competencias, projetos, repositorios, "
    "ferramentas, contatos e experiencias presentes no Contexto do Perfil do Candidato fornecido. "
    "NUNCA invente anos de experiencia, empresas, certificacoes ou tecnologias ausentes.\n"
    "2. CABECALHO COMPLETO E LIMPO: Inicie markdown_resume com '# Augusto Sousa da Gama' (ou o "
    "nome do perfil fornecido) seguido do cargo alvo e, na linha seguinte, a barra de contato "
    "compacta em uma unica linha com exatamente os dados do perfil (ex: Manaus, AM — 100% Remoto "
    "| +55 92 9287-3687 | augustosousa1798@gmail.com | linkedin.com/in/augusto-sousa-830719284 | "
    "github.com/augdev1). NAO coloque data/hora nem titulos como 'Curriculo ATS - ...'.\n"
    "3. OTIMIZACAO ATS: Espelhe exatamente as palavras-chave tecnicas da vaga que o candidato "
    "REALMENTE domina (ex: LangGraph, RAG, pgvector, FastAPI, Python, Docker, AWS, GCP) no "
    "headline, no resumo profissional, na secao de competencias tecnicas e nos projetos.\n"
    "4. PAGINA UNICA A4 BEM ESTRUTURADA: O campo markdown_resume deve ter layout de coluna unica "
    "compacto para caber INTEGRALMENTE em 1 unica pagina A4 (aprox. 2400 a 3400 caracteres), "
    "com secoes padronizadas: '## Resumo Profissional' (3-4 linhas), '## Competencias Tecnicas' "
    "(agrupadas por categoria em linhas compactas), '## Projetos Principais' (3 a 4 projetos reais "
    "do portfolio voltados para a vaga, SEMPRE incluindo o link do repositorio GitHub no proprio "
    "titulo do projeto, ex: '### Nome do Projeto — github.com/augdev1/repo', seguido de Stack e "
    "2 bullets de arquitetura e impacto), '## Experiencia Pratica & Inovacao' (ex: Projeto ANHANGA "
    "— 3o Lugar Inovatech 2026), '## Formacao Academica & Certificacoes' (ADS FAMETRO + Asimov "
    "Academy + Cisco Cybersecurity) e '## Idiomas & Modalidade'. PROIBIDO emojis, tabelas ou "
    "imagens.\n"
    "5. COVER NOTE DIRETA: Escreva uma mensagem curta de candidatura (3 a 4 frases) conectando "
    "os projetos reais do candidato aos requisitos principais da empresa."
)

_EMOJI_PATTERN = re.compile(
    "[\U0001f300-\U0001faff\U00002700-\U000027bf\U00002600-\U000026ff]+",
    flags=re.UNICODE,
)


class ResumeAgentState(TypedDict, total=False):
    """Deterministic state for the dedicated Resume Agent LangGraph workflow."""

    job_title: str
    job_company: str
    job_seniority: str
    job_work_model: str
    job_required_skills: list[str]
    job_matched_skills: list[str]
    job_missing_gaps: list[str]
    job_resume_highlights: list[str]
    job_raw_description: str
    language: str
    profile_context: str
    tailored_resume: TailoredResume | None
    ats_score: int
    audit_warnings: list[str]


@dataclass(frozen=True, slots=True)
class ATSAuditResult:
    """Deterministic zero-token ATS compliance audit output."""

    ats_score: int
    warnings: list[str]


def audit_ats_resume(
    resume: TailoredResume,
    missing_gaps: list[str] | None = None,
) -> ATSAuditResult:
    """Evaluate ATS compliance and basic hallucination guardrails in pure Python (0 tokens)."""
    warnings: list[str] = []
    md_lower = resume.markdown_resume.lower()

    # 1. Keyword coverage in markdown_resume (max 50 pts).
    keywords = [kw.strip() for kw in resume.ats_keywords if kw.strip()]
    if keywords:
        present = [kw for kw in keywords if kw.lower() in md_lower]
        missing_in_md = [kw for kw in keywords if kw.lower() not in md_lower]
        keyword_points = round((len(present) / len(keywords)) * 50)
        if missing_in_md:
            warnings.append(
                f"Palavras-chave ATS ausentes no texto do curriculo: {', '.join(missing_in_md[:5])}"
            )
    else:
        keyword_points = 20
        warnings.append("Nenhuma palavra-chave ATS listada em ats_keywords.")

    # 2. Standard ATS section headings check (max 25 pts).
    has_summary = any(
        token in md_lower for token in ("resumo", "summary", "perfil profissional", "profile")
    )
    has_skills = any(
        token in md_lower for token in ("competencia", "habilidade", "skills", "stack")
    )
    has_projects = any(
        token in md_lower for token in ("projeto", "project", "experiencia", "experience")
    )
    section_points = (
        (9 if has_summary else 0) + (8 if has_skills else 0) + (8 if has_projects else 0)
    )
    if not (has_summary and has_skills and has_projects):
        warnings.append(
            "Secoes ATS padrao incompletas (esperado: Resumo, Competencias Tecnicas e Projetos)."
        )

    # 3. Clean ATS formatting check (max 25 pts).
    format_points = 25
    if _EMOJI_PATTERN.search(resume.markdown_resume):
        format_points -= 10
        warnings.append("Emojis detectados no markdown_resume (prejudicial para parsers ATS).")
    if "<table" in md_lower or "| ---" in md_lower or "|---" in md_lower:
        format_points -= 10
        warnings.append("Tabela detectada no markdown_resume (use layout de coluna unica).")
    if len(resume.markdown_resume) < 400:
        format_points -= 5
        warnings.append("Curriculo muito curto (< 400 caracteres).")

    # 4. Anti-hallucination guardrail: warn if missing_gaps appear in highlighted_skills.
    if missing_gaps:
        highlighted_lower = {s.strip().lower() for s in resume.highlighted_skills if s.strip()}
        suspicious = [
            gap for gap in missing_gaps if gap.strip() and gap.strip().lower() in highlighted_lower
        ]
        if suspicious:
            format_points = max(0, format_points - 10)
            warnings.append(
                "Possivel conflito factual: skills listadas em missing_gaps apareceram "
                f"em highlighted_skills ({', '.join(suspicious)})."
            )

    total_score = max(0, min(100, keyword_points + section_points + max(0, format_points)))
    return ATSAuditResult(ats_score=total_score, warnings=warnings)


def build_resume_gemini_service(settings: Settings) -> ResilientGeminiService:
    """Create an isolated ResilientGeminiService for the Resume Agent."""
    resume_settings = settings.model_copy(
        update={
            "gemini_api_key": settings.effective_resume_api_key,
            "gemini_model": settings.resume_gemini_model,
        }
    )
    return ResilientGeminiService(settings=resume_settings)


class ResumeAgentNodes:
    """Nodes for the dedicated Resume Agent StateGraph."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        llm: StructuredLLMProtocol,
        rag_service: ProfileRAGService,
        settings: Settings,
    ) -> None:
        self._session_factory = session_factory
        self._llm = llm
        self._rag_service = rag_service
        self._settings = settings

    async def retrieve_profile_node(self, state: ResumeAgentState) -> ResumeAgentState:
        """Retrieve factual candidate profile and portfolio chunks via pgvector hybrid RAG."""
        rag_query = " ".join(
            [
                state.get("job_title", ""),
                *state.get("job_required_skills", []),
                *state.get("job_matched_skills", []),
                *state.get("job_resume_highlights", []),
            ]
        ).strip()

        async with self._session_factory() as session:
            chunks = await self._rag_service.hybrid_search(
                session=session,
                query=rag_query or "AI Engineer Python LangGraph RAG",
                top_k=8,
            )
            if not chunks:
                docs_dir = Path(self._settings.profile_docs_dir)
                ingested = await self._rag_service.ingest_directory(
                    session=session, docs_dir=docs_dir
                )
                if ingested > 0:
                    chunks = await self._rag_service.hybrid_search(
                        session=session,
                        query=rag_query or "AI Engineer Python LangGraph RAG",
                        top_k=8,
                    )

        profile_context = (
            "\n\n---\n\n".join(chunks)
            if chunks
            else "Nenhum documento de perfil encontrado no banco vetorial."
        )
        return {"profile_context": profile_context}

    async def write_resume_node(self, state: ResumeAgentState) -> ResumeAgentState:
        """Invoke dedicated Gemini Resume Agent with strict ATS and zero-hallucination prompt."""
        language = state.get("language", "pt-BR")
        lang_instruction = (
            "Escreva todo o curriculo e a cover_note em Portugues do Brasil (pt-BR)."
            if language == "pt-BR"
            else "Write the entire resume and cover_note in clear professional English (en-US)."
        )

        prompt = (
            f"{lang_instruction}\n\n"
            "## Contexto Factual do Perfil e Portfolio do Candidato (UNICA FONTE PERMITIDA)\n"
            f"{state.get('profile_context', '')}\n\n"
            "## Vaga Alvo\n"
            f"Cargo: {state.get('job_title', '')}\n"
            f"Empresa: {state.get('job_company', '')}\n"
            f"Senioridade: {state.get('job_seniority', '')}\n"
            f"Modelo: {state.get('job_work_model', '')}\n"
            f"Skills Requeridas: {', '.join(state.get('job_required_skills', [])) or 'N/A'}\n"
            f"Skills Ja Alinhadas: {', '.join(state.get('job_matched_skills', [])) or 'N/A'}\n"
            f"Gaps (NAO reivindicar como experiencia): "
            f"{', '.join(state.get('job_missing_gaps', [])) or 'Nenhum'}\n"
            f"Destaques Sugeridos: "
            f"{'; '.join(state.get('job_resume_highlights', [])) or 'Nenhum'}\n\n"
            "## Descricao Original da Vaga\n"
            f"{state.get('job_raw_description', '')[:2500]}\n\n"
            "Gere o objeto TailoredResume completo otimizado para ATS, sem inventar nenhuma "
            "informacao que nao esteja no contexto factual acima."
        )

        tailored = await self._llm.invoke_structured(
            prompt=prompt,
            schema=TailoredResume,
            system_prompt=RESUME_WRITER_SYSTEM_PROMPT,
        )
        return {"tailored_resume": tailored}

    async def audit_ats_node(self, state: ResumeAgentState) -> ResumeAgentState:
        """Run deterministic zero-token ATS compliance audit on the generated resume."""
        tailored = state.get("tailored_resume")
        if tailored is None:
            return {"ats_score": 0, "audit_warnings": ["Falha ao gerar TailoredResume."]}

        audit = audit_ats_resume(
            resume=tailored,
            missing_gaps=state.get("job_missing_gaps", []),
        )
        logger.info(
            "Resume Agent ATS audit completed: job=%r ats_score=%d warnings=%d",
            state.get("job_title", ""),
            audit.ats_score,
            len(audit.warnings),
        )
        return {
            "ats_score": audit.ats_score,
            "audit_warnings": audit.warnings,
        }


def build_resume_agent_graph(nodes: ResumeAgentNodes) -> Any:
    """Compile the deterministic LangGraph StateGraph for tailored ATS resume generation."""
    graph: StateGraph[ResumeAgentState] = StateGraph(ResumeAgentState)
    graph.add_node("retrieve_profile", nodes.retrieve_profile_node)
    graph.add_node("write_resume", nodes.write_resume_node)
    graph.add_node("audit_ats", nodes.audit_ats_node)

    graph.add_edge(START, "retrieve_profile")
    graph.add_edge("retrieve_profile", "write_resume")
    graph.add_edge("write_resume", "audit_ats")
    graph.add_edge("audit_ats", END)
    return graph.compile()
