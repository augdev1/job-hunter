"""Integration tests for LangGraph StateGraph transitions, RAG hybrid search, and persistence."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import select
from src.core.config import Settings
from src.core.database import DatabaseManager
from src.graph.nodes import JobHunterNodes
from src.graph.rag import ProfileRAGService
from src.graph.workflow import build_job_hunter_graph, execute_hunt_run
from src.models.job import HuntRun, JobPosting
from src.schemas.job import MatchResult, ParsedJob
from src.schemas.state import RawJobPosting
from src.tools.search_jobs import MockJobSearchProvider, compute_url_hash
from tests.conftest import FakeEmbedder, FakeStructuredLLM, RecordingNotifier


@pytest.mark.integration
@pytest.mark.asyncio
async def test_profile_rag_ingest_and_hybrid_search(db_manager: DatabaseManager) -> None:
    rag_service = ProfileRAGService(embedder=FakeEmbedder())
    docs_dir = Path("data/profile_docs")

    async with db_manager.session_factory() as session:
        ingested_first = await rag_service.ingest_directory(session=session, docs_dir=docs_dir)
        ingested_second = await rag_service.ingest_directory(session=session, docs_dir=docs_dir)
        results = await rag_service.hybrid_search(
            session=session,
            query="FastAPI Python LangGraph pgvector",
            top_k=3,
        )

    assert ingested_first >= 2
    assert ingested_second == 0  # Idempotent ingestion
    assert len(results) >= 1
    assert any("FastAPI" in chunk or "LangGraph" in chunk for chunk in results)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_state_graph_end_to_end_routing_and_persistence(
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    # Seed an already processed job to verify PostgreSQL deduplication in Collector Node.
    existing_url = "https://jobs.example.com/already-processed"
    async with db_manager.session_factory() as session:
        session.add(
            JobPosting(
                url=existing_url,
                url_hash=compute_url_hash(existing_url),
                title="Old Job",
                company="Legacy Co",
                seniority="junior",
                work_model="remoto",
                score=80,
                is_compatible=True,
                reasoning="Previously stored.",
            )
        )
        await session.commit()

    raw_batch = [
        # 1. Duplicate URL (with tracking query param) -> skipped by collector
        RawJobPosting(
            url=f"{existing_url}?utm_source=email",
            content="Duplicate job posting that should be deduplicated by hash.",
        ),
        # 2. Invalid/unparseable job -> routed to discard node without stopping batch
        RawJobPosting(
            url="https://jobs.example.com/corrupted-job",
            content="Corrupted job posting that triggers parser failure in LLM.",
        ),
        # 3. Senior job -> rejected by zero-token Rule Gatekeeper (never reaches RAG Matcher)
        RawJobPosting(
            url="https://jobs.example.com/senior-python",
            content="Vaga Desenvolvedor Python Senior remoto com 8 anos de experiencia.",
        ),
        # 4. Compatible high-score junior job -> persisted and notified
        RawJobPosting(
            url="https://jobs.example.com/junior-ai-engineer",
            content="Vaga Engenheiro de IA Junior remoto Python FastAPI LangGraph pgvector.",
        ),
        # 5. Incompatible low-score junior job -> persisted but NOT notified
        RawJobPosting(
            url="https://jobs.example.com/junior-java-trap",
            content="Vaga Junior Java Spring Boot exigindo 5 anos de experiencia comprovada.",
        ),
    ]

    fake_llm = FakeStructuredLLM(
        parsed_by_substring={
            "corrupted-job": ValueError("Invalid JSON from LLM"),
            "senior-python": ParsedJob(
                title="Desenvolvedor Python Senior",
                company="Enterprise Corp",
                url="https://jobs.example.com/senior-python",  # type: ignore[arg-type]
                seniority="senior",
                work_model="remoto",
                required_skills=["Python", "Kubernetes"],
            ),
            "junior-ai-engineer": ParsedJob(
                title="Engenheiro de IA Junior",
                company="AI Startup",
                url="https://jobs.example.com/junior-ai-engineer",  # type: ignore[arg-type]
                seniority="junior",
                work_model="remoto",
                required_skills=["Python", "FastAPI", "LangGraph", "pgvector"],
            ),
            "junior-java-trap": ParsedJob(
                title="Desenvolvedor Java Junior",
                company="Bank Corp",
                url="https://jobs.example.com/junior-java-trap",  # type: ignore[arg-type]
                seniority="junior",
                work_model="remoto",
                required_skills=["Java", "Spring Boot"],
                eliminatory_requirements=["5 anos de experiencia em Java"],
            ),
        },
        match_by_substring={
            "Titulo: Engenheiro de IA Junior": MatchResult(
                score=92,
                is_compatible=True,
                matched_skills=["Python", "FastAPI", "LangGraph", "pgvector"],
                missing_gaps=[],
                resume_highlights=["Destacar projeto RAG com pgvector e LangGraph."],
                reasoning="Excelente aderencia tecnica e de senioridade.",
            ),
            "Titulo: Desenvolvedor Java Junior": MatchResult(
                score=22,
                is_compatible=False,
                matched_skills=[],
                missing_gaps=["Java", "Spring Boot", "5 anos de experiencia"],
                resume_highlights=[],
                reasoning="Vaga armadilha com stack eliminatoria ausente no perfil.",
            ),
        },
    )

    notifier = RecordingNotifier()
    rag_service = ProfileRAGService(embedder=FakeEmbedder())
    nodes = JobHunterNodes(
        session_factory=db_manager.session_factory,
        llm=fake_llm,
        search_provider=MockJobSearchProvider(raw_batch),
        rag_service=rag_service,
        notifier=notifier,
        settings=test_settings,
    )

    run_id = uuid.uuid4()
    async with db_manager.session_factory() as session:
        session.add(HuntRun(id=run_id, status="queued", queries=["python junior remoto"]))
        await session.commit()

    final_state = await execute_hunt_run(
        run_id=run_id,
        queries=["python junior remoto"],
        session_factory=db_manager.session_factory,
        nodes=nodes,
    )

    assert final_state["collected_count"] == 5
    assert final_state["deduplicated_count"] == 1
    assert final_state["filtered_count"] == 2  # 1 parser failure + 1 gatekeeper senior rejection
    assert final_state["approved_count"] == 1
    assert final_state["notified_count"] == 1
    assert len(notifier.notifications) == 1
    assert notifier.notifications[0][0].title == "Engenheiro de IA Junior"

    # Verify zero matcher calls were made for the senior job rejected by RuleGatekeeper.
    matcher_calls = [
        prompt for schema_name, prompt in fake_llm.calls if schema_name == "MatchResult"
    ]
    assert len(matcher_calls) == 2
    assert all("Desenvolvedor Python Senior" not in prompt for prompt in matcher_calls)

    # Verify DB state for HuntRun and JobPosting.
    async with db_manager.session_factory() as session:
        run_row = (await session.execute(select(HuntRun).where(HuntRun.id == run_id))).scalar_one()
        assert run_row.status == "completed"
        assert run_row.collected_count == 5
        assert run_row.filtered_count == 2
        assert run_row.approved_count == 1

        persisted_jobs = list((await session.execute(select(JobPosting))).scalars().all())
        assert len(persisted_jobs) == 3  # 1 pre-existing + 2 newly evaluated


@pytest.mark.integration
@pytest.mark.asyncio
async def test_empty_search_results_terminates_cleanly(
    db_manager: DatabaseManager,
    test_settings: Settings,
) -> None:
    nodes = JobHunterNodes(
        session_factory=db_manager.session_factory,
        llm=FakeStructuredLLM({}, {}),
        search_provider=MockJobSearchProvider([]),
        rag_service=ProfileRAGService(embedder=FakeEmbedder()),
        notifier=RecordingNotifier(),
        settings=test_settings,
    )
    graph = build_job_hunter_graph(nodes)
    result = await graph.ainvoke({"queries": ["nonexistent role"]})

    assert result["collected_count"] == 0
    assert result["approved_count"] == 0
