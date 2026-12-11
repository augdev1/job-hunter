"""Unit tests for Pydantic v2 data contracts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from src.schemas.job import MatchResult, ParsedJob


@pytest.mark.unit
def test_parsed_job_valid_contract_and_defaults() -> None:
    job_a = ParsedJob(
        title="  Desenvolvedor Python Junior  ",
        company="Acme Tech",
        url="https://jobs.example.com/python-jr",  # type: ignore[arg-type]
        seniority="junior",
        work_model="remoto",
    )
    job_b = ParsedJob(
        title="Estagio IA",
        company="Beta Labs",
        url="https://jobs.example.com/ai-intern",  # type: ignore[arg-type]
        seniority="estagio",
        work_model="hibrido",
    )

    assert job_a.title == "Desenvolvedor Python Junior"
    assert job_a.required_skills == []
    assert job_a.eliminatory_requirements == []
    # Ensure default_factory creates independent list instances.
    job_a.required_skills.append("Python")
    assert job_b.required_skills == []


@pytest.mark.unit
def test_parsed_job_rejects_invalid_literals_and_url() -> None:
    with pytest.raises(ValidationError):
        ParsedJob(
            title="Engenheiro Staff",
            company="Acme",
            url="https://jobs.example.com/staff",  # type: ignore[arg-type]
            seniority="staff",  # type: ignore[arg-type]
            work_model="remoto",
        )

    with pytest.raises(ValidationError):
        ParsedJob(
            title="Dev Python",
            company="Acme",
            url="not-a-valid-url",  # type: ignore[arg-type]
            seniority="junior",
            work_model="remoto",
        )

    with pytest.raises(ValidationError):
        ParsedJob(
            title="Dev Python",
            company="Acme",
            url="https://jobs.example.com/1",  # type: ignore[arg-type]
            seniority="junior",
            work_model="anywhere",  # type: ignore[arg-type]
        )


@pytest.mark.unit
def test_match_result_score_bounds_and_defaults() -> None:
    valid = MatchResult(
        score=85,
        is_compatible=True,
        reasoning="Forte alinhamento em Python, FastAPI e pgvector.",
    )
    assert valid.score == 85
    assert valid.matched_skills == []
    assert valid.missing_gaps == []
    assert valid.resume_highlights == []

    with pytest.raises(ValidationError):
        MatchResult(score=-1, is_compatible=False, reasoning="Score negativo invalido.")

    with pytest.raises(ValidationError):
        MatchResult(score=101, is_compatible=True, reasoning="Score acima de 100 invalido.")


@pytest.mark.unit
def test_contracts_forbid_extra_fields() -> None:
    with pytest.raises(ValidationError):
        MatchResult(
            score=70,
            is_compatible=True,
            reasoning="Valido",
            hallucinated_field="should fail",  # type: ignore[call-arg]
        )
