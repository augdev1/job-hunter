"""Unit tests for the zero-token deterministic RuleGatekeeper."""

from __future__ import annotations

import pytest
from src.graph.nodes import RuleGatekeeper
from src.schemas.job import ParsedJob


def _make_job(
    seniority: str = "junior",
    work_model: str = "remoto",
    location: str | None = None,
    posted_days_ago: int | None = None,
) -> ParsedJob:
    return ParsedJob(
        title="Desenvolvedor Python",
        company="Tech Corp",
        url="https://jobs.example.com/job-1",  # type: ignore[arg-type]
        seniority=seniority,  # type: ignore[arg-type]
        work_model=work_model,  # type: ignore[arg-type]
        location=location,
        posted_days_ago=posted_days_ago,
    )


@pytest.mark.unit
@pytest.mark.parametrize("seniority", ["pleno", "senior"])
def test_gatekeeper_rejects_disallowed_seniorities(seniority: str) -> None:
    gatekeeper = RuleGatekeeper(
        disallowed_seniorities={"pleno", "senior"},
        allowed_onsite_regions={"sao paulo", "campinas"},
    )
    decision = gatekeeper.evaluate(_make_job(seniority=seniority))
    assert decision.passed is False
    assert decision.reason is not None
    assert seniority in decision.reason


@pytest.mark.unit
@pytest.mark.parametrize("seniority", ["estagio", "trainee", "junior", "nao_informado"])
def test_gatekeeper_accepts_allowed_seniorities_remote(seniority: str) -> None:
    gatekeeper = RuleGatekeeper(
        disallowed_seniorities={"pleno", "senior"},
        allowed_onsite_regions={"sao paulo", "campinas"},
    )
    decision = gatekeeper.evaluate(_make_job(seniority=seniority, work_model="remoto"))
    assert decision.passed is True
    assert decision.reason is None


@pytest.mark.unit
def test_gatekeeper_onsite_region_filtering() -> None:
    gatekeeper = RuleGatekeeper(
        disallowed_seniorities={"pleno", "senior"},
        allowed_onsite_regions={"sao paulo", "sp", "campinas"},
    )

    # Allowed onsite region (with accent normalization).
    accepted = gatekeeper.evaluate(
        _make_job(seniority="junior", work_model="presencial", location="São Paulo - SP")
    )
    assert accepted.passed is True

    # Disallowed onsite region.
    rejected = gatekeeper.evaluate(
        _make_job(seniority="junior", work_model="presencial", location="Curitiba - PR")
    )
    assert rejected.passed is False
    assert rejected.reason is not None

    # Onsite with missing location is rejected.
    rejected_missing = gatekeeper.evaluate(
        _make_job(seniority="junior", work_model="presencial", location=None)
    )
    assert rejected_missing.passed is False


@pytest.mark.unit
def test_gatekeeper_hybrid_only_allowed_in_target_region() -> None:
    gatekeeper = RuleGatekeeper(
        disallowed_seniorities={"pleno", "senior"},
        allowed_onsite_regions={"manaus", "am", "amazonas"},
    )

    # Hybrid in Manaus is accepted.
    assert (
        gatekeeper.evaluate(
            _make_job(seniority="junior", work_model="hibrido", location="Manaus - AM")
        ).passed
        is True
    )

    # Hybrid outside Manaus is rejected.
    assert (
        gatekeeper.evaluate(
            _make_job(seniority="junior", work_model="hibrido", location="Sao Paulo - SP")
        ).passed
        is False
    )

    # Remote outside Manaus is always accepted.
    assert (
        gatekeeper.evaluate(
            _make_job(seniority="junior", work_model="remoto", location="Sao Paulo - SP")
        ).passed
        is True
    )


@pytest.mark.unit
def test_gatekeeper_rejects_jobs_older_than_60_days() -> None:
    gatekeeper = RuleGatekeeper(
        disallowed_seniorities={"pleno", "senior"},
        allowed_onsite_regions={"manaus", "am", "amazonas"},
        max_job_age_days=60,
    )
    assert gatekeeper.evaluate(_make_job(posted_days_ago=15)).passed is True
    assert gatekeeper.evaluate(_make_job(posted_days_ago=60)).passed is True
    rejected = gatekeeper.evaluate(_make_job(posted_days_ago=61))
    assert rejected.passed is False
    assert rejected.reason is not None
    assert "61 dias" in rejected.reason
