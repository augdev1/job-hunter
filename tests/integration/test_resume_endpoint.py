"""Integration tests for GET/POST /api/v1/jobs/{job_id}/resume with DB caching."""

from __future__ import annotations

import uuid
from typing import TypeVar

import httpx
import pytest
from httpx import ASGITransport
from pydantic import BaseModel
from src.api.deps import get_app_settings, get_database_manager, get_resume_agent_nodes
from src.core.config import Settings
from src.core.database import DatabaseManager
from src.graph.rag import ProfileRAGService
from src.graph.resume_agent import ResumeAgentNodes
from src.main import create_app
from src.models.job import JobPosting
from src.schemas.resume import TailoredProjectItem, TailoredResume
from src.tools.search_jobs import compute_url_hash
from tests.conftest import FakeEmbedder

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class FakeResumeLLM:
    """Zero-cost fake LLM returning a clean ATS TailoredResume and counting invocations."""

    def __init__(self) -> None:
        self.call_count = 0

    async def invoke_structured(
        self,
        prompt: str,
        schema: type[SchemaT],
        system_prompt: str | None = None,
    ) -> SchemaT:
        del prompt, system_prompt
        self.call_count += 1
        result = TailoredResume(
            headline=f"AI Engineer Junior (v{self.call_count}) | LangGraph & pgvector",
            professional_summary=(
                "AI Engineer com experiencia pratica em Python, FastAPI, LangGraph, RAG "
                "hibrido em PostgreSQL com pgvector e deploy em Docker."
            ),
            ats_keywords=["Python", "FastAPI", "LangGraph", "RAG", "pgvector"],
            highlighted_skills=["Python", "FastAPI", "LangGraph", "RAG", "pgvector"],
            tailored_projects=[
                TailoredProjectItem(
                    name="Copywriting Assistant Engine",
                    repository_url="https://github.com/augdev1/langchain-copy_chat",
                    stack=["Python", "FastAPI", "LangGraph", "pgvector"],
                    impact_bullets=[
                        "Orquestracao com LangGraph, RAG em pgvector e NeMo Guardrails."
                    ],
                )
            ],
            cover_note=(
                "Tenho portfolio comprovado com LangGraph, RAG em pgvector e FastAPI em producao."
            ),
            markdown_resume=(
                "# Augusto Sousa - AI Engineer Junior\n\n"
                "## Resumo Profissional\n"
                "AI Engineer especializado em agentes com LangGraph, Python, FastAPI e RAG "
                "sobre PostgreSQL pgvector.\n\n"
                "## Competencias Tecnicas\n"
                "- Python, FastAPI, LangGraph, RAG, pgvector, Docker, AWS, GCP\n\n"
                "## Projetos Relevantes\n"
                "### Copywriting Assistant Engine\n"
                "- Microsservico assincrono com FastAPI, LangGraph, RAG em pgvector e guardrails.\n"
                "- Arquitetura de alta confiabilidade com validacao estruturada Pydantic v2.\n"
            ),
        )
        return schema.model_validate(result.model_dump())


@pytest.mark.integration
@pytest.mark.asyncio
async def test_resume_generation_caching_and_regeneration(
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    job_id = uuid.uuid4()
    async with db_manager.session_factory() as session:
        session.add(
            JobPosting(
                id=job_id,
                url="https://jobs.example.com/ai-engineer-jr-resume-test",
                url_hash=compute_url_hash("https://jobs.example.com/ai-engineer-jr-resume-test"),
                title="AI Engineer Junior",
                company="NeuralWorks",
                seniority="junior",
                work_model="remoto",
                required_skills=["Python", "FastAPI", "LangGraph", "RAG", "pgvector"],
                matched_skills=["Python", "FastAPI", "LangGraph", "RAG", "pgvector"],
                missing_gaps=["Kubernetes"],
                resume_highlights=["Destacar projeto langchain-copy_chat e FinDocs AI."],
                raw_description="Vaga para AI Engineer Junior trabalhando com LangGraph e RAG.",
                score=94,
                is_compatible=True,
                reasoning="Aderencia excelente.",
            )
        )
        await session.commit()

    fake_llm = FakeResumeLLM()
    resume_nodes = ResumeAgentNodes(
        session_factory=db_manager.session_factory,
        llm=fake_llm,
        rag_service=ProfileRAGService(embedder=FakeEmbedder()),
        settings=test_settings,
    )

    app = create_app(settings=test_settings)
    app.dependency_overrides[get_app_settings] = lambda: test_settings
    app.dependency_overrides[get_database_manager] = lambda: db_manager
    app.dependency_overrides[get_resume_agent_nodes] = lambda: resume_nodes

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. GET before generation returns 404.
        get_empty = await client.get(f"/api/v1/jobs/{job_id}/resume")
        assert get_empty.status_code == 404

        # 2. First POST invokes Resume Agent and caches in DB.
        first_post = await client.post(
            f"/api/v1/jobs/{job_id}/resume",
            json={"force_regenerate": False, "language": "pt-BR"},
        )
        assert first_post.status_code == 200
        data_first = first_post.json()
        assert data_first["cached"] is False
        assert data_first["ats_score"] == 100
        assert fake_llm.call_count == 1

        # 3. Second POST without force_regenerate returns cached copy (0 LLM calls).
        second_post = await client.post(
            f"/api/v1/jobs/{job_id}/resume",
            json={"force_regenerate": False, "language": "pt-BR"},
        )
        assert second_post.status_code == 200
        assert second_post.json()["cached"] is True
        assert fake_llm.call_count == 1

        # 4. POST with force_regenerate=True invokes Resume Agent again.
        regen_post = await client.post(
            f"/api/v1/jobs/{job_id}/resume",
            json={"force_regenerate": True, "language": "pt-BR"},
        )
        assert regen_post.status_code == 200
        assert regen_post.json()["cached"] is False
        assert "v2" in regen_post.json()["headline"]
        assert fake_llm.call_count == 2
