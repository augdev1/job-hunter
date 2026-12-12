"""Integration tests for FastAPI v1 endpoints and OpenAPI contracts."""

from __future__ import annotations

import uuid

import httpx
import pytest
from httpx import ASGITransport
from src.api.deps import get_app_settings, get_database_manager, get_job_hunter_nodes
from src.core.config import Settings
from src.core.database import DatabaseManager
from src.graph.nodes import JobHunterNodes
from src.graph.rag import ProfileRAGService
from src.main import create_app
from src.models.job import JobPosting
from src.schemas.job import MatchResult, ParsedJob
from src.schemas.state import RawJobPosting
from src.tools.search_jobs import MockJobSearchProvider, compute_url_hash
from tests.conftest import FakeEmbedder, FakeStructuredLLM, RecordingNotifier


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_and_jobs_crud_endpoints(
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    app = create_app(settings=test_settings)
    app.dependency_overrides[get_app_settings] = lambda: test_settings
    app.dependency_overrides[get_database_manager] = lambda: db_manager

    # Seed two jobs directly to test pagination, filters, detail, and status PATCH.
    job_high_id = uuid.uuid4()
    job_low_id = uuid.uuid4()
    async with db_manager.session_factory() as session:
        session.add_all(
            [
                JobPosting(
                    id=job_high_id,
                    url="https://jobs.example.com/python-jr-1",
                    url_hash=compute_url_hash("https://jobs.example.com/python-jr-1"),
                    title="Desenvolvedor Python Junior",
                    company="Alpha AI",
                    seniority="junior",
                    work_model="remoto",
                    required_skills=["Python", "FastAPI", "PostgreSQL"],
                    eliminatory_requirements=["Python 3.12"],
                    score=90,
                    is_compatible=True,
                    matched_skills=["Python", "FastAPI", "PostgreSQL"],
                    missing_gaps=["Kubernetes"],
                    resume_highlights=["Destacar API FastAPI assincrona com pgvector."],
                    reasoning="Alta compatibilidade com o perfil do candidato.",
                    application_status="new",
                    notified=True,
                ),
                JobPosting(
                    id=job_low_id,
                    url="https://jobs.example.com/estagio-qa-2",
                    url_hash=compute_url_hash("https://jobs.example.com/estagio-qa-2"),
                    title="Estagio QA",
                    company="Beta Corp",
                    seniority="estagio",
                    work_model="hibrido",
                    location="Sao Paulo - SP",
                    required_skills=["Cypress", "Selenium"],
                    score=45,
                    is_compatible=False,
                    matched_skills=[],
                    missing_gaps=["Cypress", "Selenium"],
                    resume_highlights=[],
                    reasoning="Foco fora da especialidade principal.",
                    application_status="new",
                    notified=False,
                ),
            ]
        )
        await session.commit()

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. GET /health
        health_resp = await client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["status"] == "ok"
        assert health_resp.json()["database"] == "connected"

        # 2. GET /api/v1/jobs with filters & pagination
        list_all = await client.get("/api/v1/jobs?limit=10&offset=0")
        assert list_all.status_code == 200
        body_all = list_all.json()
        assert body_all["total"] == 2
        assert len(body_all["items"]) == 2
        assert body_all["items"][0]["score"] == 90  # Ordered descending by score

        list_filtered = await client.get(
            "/api/v1/jobs?min_score=80&seniority=junior&work_model=remoto&is_compatible=true"
        )
        assert list_filtered.status_code == 200
        body_filtered = list_filtered.json()
        assert body_filtered["total"] == 1
        assert body_filtered["items"][0]["id"] == str(job_high_id)

        # 3. GET /api/v1/jobs/{job_id}
        detail_resp = await client.get(f"/api/v1/jobs/{job_high_id}")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert detail["match_result"]["score"] == 90
        assert detail["missing_gaps"] == ["Kubernetes"]
        assert detail["resume_highlights"] == ["Destacar API FastAPI assincrona com pgvector."]

        missing_resp = await client.get(f"/api/v1/jobs/{uuid.uuid4()}")
        assert missing_resp.status_code == 404

        # 4. PATCH /api/v1/jobs/{job_id}/status
        patch_resp = await client.patch(
            f"/api/v1/jobs/{job_high_id}/status",
            json={"status": "applied"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["application_status"] == "applied"

        invalid_patch = await client.patch(
            f"/api/v1/jobs/{job_high_id}/status",
            json={"status": "interviewing_invalid"},
        )
        assert invalid_patch.status_code == 422

        # 5. GET /api/v1/jobs/regional-match?region=manaus
        # Seed a hybrid job in Manaus and a hybrid job in Sao Paulo
        manaus_id = uuid.uuid4()
        sp_hybrid_id = uuid.uuid4()
        async with db_manager.session_factory() as session:
            session.add_all(
                [
                    JobPosting(
                        id=manaus_id,
                        url="https://jobs.example.com/ai-hibrido-manaus",
                        url_hash=compute_url_hash("https://jobs.example.com/ai-hibrido-manaus"),
                        title="AI Engineer Junior Manaus",
                        company="Polo Digital AM",
                        seniority="junior",
                        work_model="hibrido",
                        location="Manaus - AM",
                        score=88,
                        is_compatible=True,
                        reasoning="Hibrido em Manaus.",
                    ),
                    JobPosting(
                        id=sp_hybrid_id,
                        url="https://jobs.example.com/ai-hibrido-sp",
                        url_hash=compute_url_hash("https://jobs.example.com/ai-hibrido-sp"),
                        title="AI Engineer Junior SP",
                        company="Faria Lima AI",
                        seniority="junior",
                        work_model="hibrido",
                        location="Sao Paulo - SP",
                        score=91,
                        is_compatible=True,
                        reasoning="Hibrido fora de Manaus.",
                    ),
                ]
            )
            await session.commit()

        regional_resp = await client.get("/api/v1/jobs/regional-match?region=manaus")
        assert regional_resp.status_code == 200
        regional_ids = {item["id"] for item in regional_resp.json()["items"]}
        assert str(job_high_id) in regional_ids  # remoto anywhere
        assert str(manaus_id) in regional_ids  # hibrido in Manaus
        assert str(sp_hybrid_id) not in regional_ids  # hibrido outside Manaus excluded


@pytest.mark.integration
@pytest.mark.asyncio
async def test_hunt_trigger_and_status_endpoints(
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    fake_llm = FakeStructuredLLM(
        parsed_by_substring={
            "backend-python-jr": ParsedJob(
                title="Desenvolvedor Backend Python Junior",
                company="Cloudify",
                url="https://jobs.example.com/backend-python-jr",  # type: ignore[arg-type]
                seniority="junior",
                work_model="remoto",
                required_skills=["Python", "FastAPI", "Docker"],
            ),
        },
        match_by_substring={
            "Desenvolvedor Backend Python Junior": MatchResult(
                score=86,
                is_compatible=True,
                matched_skills=["Python", "FastAPI", "Docker"],
                missing_gaps=[],
                resume_highlights=["Experiencia pratica com FastAPI e Docker."],
                reasoning="Vaga aderente ao perfil.",
            ),
        },
    )

    nodes = JobHunterNodes(
        session_factory=db_manager.session_factory,
        llm=fake_llm,
        search_provider=MockJobSearchProvider(
            [
                RawJobPosting(
                    url="https://jobs.example.com/backend-python-jr",
                    content="Vaga Desenvolvedor Backend Python Junior remoto com FastAPI e Docker.",
                )
            ]
        ),
        rag_service=ProfileRAGService(embedder=FakeEmbedder()),
        notifier=RecordingNotifier(),
        settings=test_settings,
    )

    app = create_app(settings=test_settings)
    app.dependency_overrides[get_app_settings] = lambda: test_settings
    app.dependency_overrides[get_database_manager] = lambda: db_manager
    app.dependency_overrides[get_job_hunter_nodes] = lambda: nodes

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        trigger_resp = await client.post(
            "/api/v1/hunts/trigger",
            json={"queries": ["vaga python junior remoto"]},
        )
        assert trigger_resp.status_code == 202
        trigger_data = trigger_resp.json()
        run_id = trigger_data["run_id"]
        assert trigger_data["status"] == "queued"

        # Starlette executes BackgroundTasks before returning in ASGITransport,
        # so the hunt run should now be completed.
        status_resp = await client.get(f"/api/v1/hunts/{run_id}")
        assert status_resp.status_code == 200
        status_data = status_resp.json()
        assert status_data["status"] == "completed"
        assert status_data["collected_count"] == 1
        assert status_data["approved_count"] == 1
        assert status_data["notified_count"] == 1

        # Verify OpenAPI schema exposes all v1 routes.
        openapi_resp = await client.get("/openapi.json")
        assert openapi_resp.status_code == 200
        paths = openapi_resp.json()["paths"]
        assert "/health" in paths
        assert "/api/v1/hunts/trigger" in paths
        assert "/api/v1/hunts/{run_id}" in paths
        assert "/api/v1/jobs" in paths
        assert "/api/v1/jobs/{job_id}" in paths
        assert "/api/v1/jobs/{job_id}/status" in paths
