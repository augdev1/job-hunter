"""Evaluation Harness running against the real Google Gemini model over the Golden Dataset."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from src.core.config import Settings
from src.core.llm import ResilientGeminiService
from src.graph.nodes import MATCHER_SYSTEM_PROMPT, PARSER_SYSTEM_PROMPT
from src.schemas.job import MatchResult, ParsedJob

GOLDEN_DATASET_PATH = Path(__file__).parent / "golden_jobs.json"
PROFILE_DOCS_DIR = Path("data/profile_docs")


def _load_profile_context() -> str:
    docs = sorted(
        p for p in PROFILE_DOCS_DIR.iterdir() if p.is_file() and p.suffix in {".md", ".txt"}
    )
    return "\n\n---\n\n".join(doc.read_text(encoding="utf-8") for doc in docs)


def _load_golden_jobs() -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = json.loads(GOLDEN_DATASET_PATH.read_text(encoding="utf-8"))
    return data


@pytest.mark.harness
@pytest.mark.asyncio
async def test_eval_harness_against_real_gemini() -> None:
    """Validate 100% schema compliance, 0% trap false positives, and +/-10 score margin."""
    loaded_settings = Settings()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip() or loaded_settings.gemini_api_key.strip()
    require_real = os.environ.get("REQUIRE_REAL_GEMINI", "false").lower() == "true"

    if not api_key or api_key == "your-gemini-api-key-here":
        if require_real:
            pytest.fail("GEMINI_API_KEY is required when REQUIRE_REAL_GEMINI=true.")
        pytest.skip("GEMINI_API_KEY not set; skipping real Gemini Eval Harness.")

    settings = Settings(
        GEMINI_API_KEY=api_key,
        GEMINI_MODEL=os.environ.get("GEMINI_MODEL", loaded_settings.gemini_model),
        LLM_MAX_CONCURRENCY=1,
        LLM_MAX_RETRIES=5,
        LLM_TEMPERATURE=0.0,
    )
    llm = ResilientGeminiService(settings=settings)
    profile_context = _load_profile_context()
    golden_jobs = _load_golden_jobs()

    total_jobs = len(golden_jobs)
    schema_valid_count = 0
    trap_false_positives: list[str] = []
    score_failures: list[str] = []
    compatibility_failures: list[str] = []

    for item in golden_jobs:
        job_id = str(item["id"])
        parse_prompt = f"URL da vaga: {item['url']}\n\nTexto completo da vaga:\n{item['raw_text']}"
        parsed = await llm.invoke_structured(
            prompt=parse_prompt,
            schema=ParsedJob,
            system_prompt=PARSER_SYSTEM_PROMPT,
        )
        assert isinstance(parsed, ParsedJob)

        eliminatory_text = ", ".join(parsed.eliminatory_requirements) or "Nenhum"
        match_prompt = (
            "## Contexto Recuperado do Perfil do Candidato (RAG)\n"
            f"{profile_context}\n\n"
            "## Dados Estruturados da Vaga\n"
            f"Titulo: {parsed.title}\n"
            f"Empresa: {parsed.company}\n"
            f"Senioridade: {parsed.seniority}\n"
            f"Modelo de trabalho: {parsed.work_model}\n"
            f"Localizacao: {parsed.location or 'Nao informada'}\n"
            f"Skills requeridas: {', '.join(parsed.required_skills) or 'Nenhuma'}\n"
            f"Requisitos eliminatorios: {eliminatory_text}\n\n"
            "## Descricao Original da Vaga\n"
            f"{item['raw_text']}\n\n"
            "Avalie a aderencia do candidato a esta vaga."
        )
        match = await llm.invoke_structured(
            prompt=match_prompt,
            schema=MatchResult,
            system_prompt=MATCHER_SYSTEM_PROMPT,
        )
        assert isinstance(match, MatchResult)
        schema_valid_count += 1

        is_trap = bool(item["is_trap"])
        expected_compatible = bool(item["expected_compatible"])
        expected_score = int(item["expected_score"])
        tolerance = int(item.get("score_tolerance", 10))

        if is_trap and match.is_compatible:
            trap_false_positives.append(
                f"{job_id}: expected is_compatible=False on trap job, "
                f"got True (score={match.score})"
            )

        if match.is_compatible != expected_compatible:
            compatibility_failures.append(
                f"{job_id}: expected is_compatible={expected_compatible}, got {match.is_compatible}"
            )

        if abs(match.score - expected_score) > tolerance:
            score_failures.append(
                f"{job_id}: expected score {expected_score} (+/- {tolerance}), got {match.score}"
            )

    # Metric 1: 100% Pydantic schema compliance.
    assert schema_valid_count == total_jobs

    # Metric 2: 0% false positives on trap jobs.
    assert not trap_false_positives, f"Trap false positives detected: {trap_false_positives}"

    # Metric 3: Compatibility accuracy and score margin within +/- 10 points tolerance.
    assert not compatibility_failures, f"Compatibility mismatches: {compatibility_failures}"
    assert not score_failures, f"Score tolerance breaches: {score_failures}"
