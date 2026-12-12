"""Evaluation Harness for the dedicated ATS Resume Agent against real Google Gemini."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from src.core.config import Settings
from src.graph.resume_agent import (
    RESUME_WRITER_SYSTEM_PROMPT,
    audit_ats_resume,
    build_resume_gemini_service,
)
from src.schemas.resume import TailoredResume

PROFILE_DOCS_DIR = Path("data/profile_docs")


def _load_profile_context() -> str:
    docs = sorted(
        p for p in PROFILE_DOCS_DIR.iterdir() if p.is_file() and p.suffix in {".md", ".txt"}
    )
    return "\n\n---\n\n".join(doc.read_text(encoding="utf-8") for doc in docs)


@pytest.mark.harness
@pytest.mark.asyncio
async def test_resume_agent_eval_harness_against_real_gemini() -> None:
    """Validate ATS compliance (>=80), schema validity, and zero hallucination on real Gemini."""
    loaded = Settings()
    api_key = (
        os.environ.get("RESUME_GEMINI_API_KEY", "").strip()
        or os.environ.get("GEMINI_API_KEY", "").strip()
        or loaded.effective_resume_api_key
    )
    require_real = os.environ.get("REQUIRE_REAL_GEMINI", "false").lower() == "true"

    if not api_key or api_key == "your-gemini-api-key-here":
        if require_real:
            pytest.fail("GEMINI_API_KEY or RESUME_GEMINI_API_KEY is required.")
        pytest.skip("No real Gemini API key configured; skipping Resume Eval Harness.")

    settings = Settings(
        GEMINI_API_KEY=api_key,
        RESUME_GEMINI_API_KEY=api_key,
        RESUME_GEMINI_MODEL=os.environ.get("RESUME_GEMINI_MODEL", loaded.resume_gemini_model),
        LLM_MAX_CONCURRENCY=1,
        LLM_MAX_RETRIES=5,
        LLM_TEMPERATURE=0.0,
    )
    llm = build_resume_gemini_service(settings=settings)
    profile_context = _load_profile_context()

    prompt = (
        "Escreva todo o curriculo e a cover_note em Portugues do Brasil (pt-BR).\n\n"
        "## Contexto Factual do Perfil e Portfolio do Candidato (UNICA FONTE PERMITIDA)\n"
        f"{profile_context}\n\n"
        "## Vaga Alvo\n"
        "Cargo: Applied AI Engineer Junior\n"
        "Empresa: Vertex Labs Brasil\n"
        "Senioridade: junior\n"
        "Modelo: remoto\n"
        "Skills Requeridas: Python, FastAPI, LangGraph, RAG, pgvector, Docker, AWS\n"
        "Skills Ja Alinhadas: Python, FastAPI, LangGraph, RAG, pgvector, Docker, AWS\n"
        "Gaps (NAO reivindicar como experiencia): Kubernetes, Terraform\n"
        "Destaques Sugeridos: Destacar langchain-copy_chat, artefact_ai_fullstack e "
        "business_intelligence_data com seus links GitHub.\n\n"
        "Gere o TailoredResume completo otimizado para ATS sem inventar nenhuma informacao."
    )

    tailored = await llm.invoke_structured(
        prompt=prompt,
        schema=TailoredResume,
        system_prompt=RESUME_WRITER_SYSTEM_PROMPT,
    )

    # 1. Strict Pydantic v2 schema compliance.
    assert isinstance(tailored, TailoredResume)
    assert len(tailored.tailored_projects) >= 2

    # 2. Deterministic ATS audit score >= 80 with zero structural/emoji/table violations.
    audit = audit_ats_resume(resume=tailored, missing_gaps=["Kubernetes", "Terraform"])
    assert audit.ats_score >= 80, f"ATS score too low ({audit.ats_score}): {audit.warnings}"

    # 3. Real candidate skills mirrored in Markdown resume.
    md_lower = tailored.markdown_resume.lower()
    for expected_kw in ("python", "fastapi", "langgraph", "rag", "pgvector"):
        assert expected_kw in md_lower, f"Expected ATS keyword '{expected_kw}' missing in resume."

    # 4. Zero-hallucination check: must NOT claim unpossessed stacks or gaps.
    highlighted_lower = {s.lower() for s in tailored.highlighted_skills}
    for forbidden in ("java", "spring boot", "swift", "objective-c", "kubernetes", "terraform"):
        assert forbidden not in highlighted_lower, f"Hallucinated skill claimed: {forbidden}"
