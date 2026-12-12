"""Unit tests for the dedicated Resume Agent contracts, ATS auditor, and isolated API key config."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from src.core.config import Settings
from src.graph.resume_agent import audit_ats_resume
from src.schemas.resume import TailoredProjectItem, TailoredResume


@pytest.mark.unit
def test_resume_api_key_isolation_and_fallback() -> None:
    fallback_settings = Settings(GEMINI_API_KEY="primary-key", RESUME_GEMINI_API_KEY="")
    assert fallback_settings.effective_resume_api_key == "primary-key"

    isolated_settings = Settings(
        GEMINI_API_KEY="primary-key",
        RESUME_GEMINI_API_KEY="isolated-resume-key",
    )
    assert isolated_settings.effective_resume_api_key == "isolated-resume-key"


@pytest.mark.unit
def test_audit_ats_resume_high_score_for_clean_ats_resume() -> None:
    resume = TailoredResume(
        headline="AI Engineer Junior | Python, LangGraph, RAG e pgvector",
        professional_summary=(
            "AI Engineer focado em sistemas de IA Generativa em producao com Python, FastAPI, "
            "LangGraph, RAG hibrido sobre PostgreSQL com pgvector e Docker."
        ),
        ats_keywords=["Python", "FastAPI", "LangGraph", "RAG", "pgvector", "Docker"],
        highlighted_skills=["Python", "FastAPI", "LangGraph", "RAG", "pgvector", "Docker"],
        tailored_projects=[
            TailoredProjectItem(
                name="Job Hunter Agent",
                repository_url="https://github.com/augdev1",
                stack=["Python", "FastAPI", "LangGraph", "pgvector", "Docker"],
                impact_bullets=["Orquestracao deterministica com LangGraph e RAG hibrido."],
            )
        ],
        cover_note=(
            "Ola equipe, desenvolvi projetos reais em producao com Python, FastAPI, LangGraph "
            "e pgvector que se alinham diretamente aos requisitos desta vaga."
        ),
        markdown_resume=(
            "# Augusto Sousa - AI Engineer Junior\n\n"
            "## Resumo Profissional\n"
            "AI Engineer com foco em agentes autonomos em Python, FastAPI, LangGraph, RAG "
            "hibrido com PostgreSQL pgvector e containerizacao em Docker.\n\n"
            "## Competencias Tecnicas\n"
            "- Python, FastAPI, LangGraph, RAG, pgvector, Docker, GitHub Actions\n\n"
            "## Projetos Relevantes\n"
            "### Job Hunter Agent\n"
            "- Implementacao de maquina de estados deterministica com LangGraph e busca "
            "vetorial hibrida no PostgreSQL com pgvector, empacotada em Docker.\n"
            "- Validacao rigorosa de contratos com Pydantic v2 e suite de Eval Harness.\n"
        ),
    )

    audit = audit_ats_resume(resume=resume, missing_gaps=["Kubernetes"])
    assert audit.ats_score == 100
    assert audit.warnings == []


@pytest.mark.unit
def test_audit_ats_resume_penalizes_tables_missing_keywords_and_gap_hallucination() -> None:
    resume = TailoredResume(
        headline="AI Engineer",
        professional_summary="Resumo profissional curto focado em sistemas de IA em producao.",
        ats_keywords=["LangGraph", "Kubernetes"],
        highlighted_skills=["Python", "Kubernetes"],
        cover_note="Mensagem direta de candidatura conectando projetos reais a vaga alvo.",
        markdown_resume=(
            "# Augusto Sousa\n\n"
            "| Coluna A | Coluna B |\n"
            "| --- | --- |\n"
            "| Python | FastAPI |\n"
            "Curriculo sem as secoes padrao ATS e sem a palavra chave exigida."
        ),
    )

    audit = audit_ats_resume(resume=resume, missing_gaps=["Kubernetes"])
    assert audit.ats_score < 60
    assert any("Tabela detectada" in w for w in audit.warnings)
    assert any("missing_gaps" in w for w in audit.warnings)


@pytest.mark.unit
def test_tailored_resume_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        TailoredResume(
            headline="AI Engineer",
            professional_summary="Resumo profissional valido com mais de trinta caracteres.",
            cover_note="Carta curta valida com mais de vinte caracteres.",
            markdown_resume="x" * 120,
            invented_field="not allowed",  # type: ignore[call-arg]
        )
