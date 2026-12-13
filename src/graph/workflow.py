"""Deterministic LangGraph StateGraph wiring and background hunt runner."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.graph.nodes import JobHunterNodes
from src.models.job import HuntRun
from src.schemas.state import JobHunterState

logger = logging.getLogger(__name__)


def _route_after_collector(state: JobHunterState) -> Literal["parser", "end"]:
    pending = state.get("pending_raw_jobs", [])
    if pending:
        return "parser"
    return "end"


def _route_after_parser(state: JobHunterState) -> Literal["rule_gatekeeper", "discard"]:
    if state.get("current_parsed_job") is not None and not state.get("current_error"):
        return "rule_gatekeeper"
    return "discard"


def _route_after_gatekeeper(state: JobHunterState) -> Literal["rag_matcher", "discard"]:
    if not state.get("current_error"):
        return "rag_matcher"
    return "discard"


def _route_after_matcher(state: JobHunterState) -> Literal["persistence_notifier", "discard"]:
    if state.get("current_match_result") is not None and not state.get("current_error"):
        return "persistence_notifier"
    return "discard"


def _route_next_job(state: JobHunterState) -> Literal["parser", "end"]:
    pending = state.get("pending_raw_jobs", [])
    current_index = state.get("current_index", 0)
    if current_index < len(pending):
        return "parser"
    return "end"


def build_job_hunter_graph(nodes: JobHunterNodes) -> Any:
    """Compile the deterministic LangGraph StateGraph for job hunting."""
    graph: StateGraph[JobHunterState] = StateGraph(JobHunterState)

    graph.add_node("collector", nodes.collector_node)
    graph.add_node("parser", nodes.parser_node)
    graph.add_node("rule_gatekeeper", nodes.rule_gatekeeper_node)
    graph.add_node("rag_matcher", nodes.rag_matcher_node)
    graph.add_node("persistence_notifier", nodes.persistence_notifier_node)
    graph.add_node("discard", nodes.discard_node)

    graph.add_edge(START, "collector")
    graph.add_conditional_edges(
        "collector",
        _route_after_collector,
        {"parser": "parser", "end": END},
    )
    graph.add_conditional_edges(
        "parser",
        _route_after_parser,
        {"rule_gatekeeper": "rule_gatekeeper", "discard": "discard"},
    )
    graph.add_conditional_edges(
        "rule_gatekeeper",
        _route_after_gatekeeper,
        {"rag_matcher": "rag_matcher", "discard": "discard"},
    )
    graph.add_conditional_edges(
        "rag_matcher",
        _route_after_matcher,
        {"persistence_notifier": "persistence_notifier", "discard": "discard"},
    )
    graph.add_conditional_edges(
        "persistence_notifier",
        _route_next_job,
        {"parser": "parser", "end": END},
    )
    graph.add_conditional_edges(
        "discard",
        _route_next_job,
        {"parser": "parser", "end": END},
    )

    return graph.compile()


async def execute_hunt_run(
    run_id: uuid.UUID,
    queries: list[str],
    session_factory: async_sessionmaker[AsyncSession],
    nodes: JobHunterNodes,
    include_domains: list[str] | None = None,
) -> JobHunterState:
    """Execute a hunt run end-to-end and persist lifecycle status updates to HuntRun."""
    async with session_factory() as session:
        run_row = (
            await session.execute(select(HuntRun).where(HuntRun.id == run_id))
        ).scalar_one_or_none()
        if run_row is not None:
            run_row.status = "running"
            run_row.started_at = datetime.now(UTC)
            await session.commit()

    compiled_graph = build_job_hunter_graph(nodes)
    initial_state: JobHunterState = {
        "run_id": str(run_id),
        "queries": queries,
        "include_domains": include_domains,
    }

    try:
        final_state: JobHunterState = await compiled_graph.ainvoke(
            initial_state,
            config={"recursion_limit": 200},
        )
    except Exception as exc:
        logger.exception("Hunt run %s failed with unhandled error: %s", run_id, exc)
        async with session_factory() as session:
            run_row = (
                await session.execute(select(HuntRun).where(HuntRun.id == run_id))
            ).scalar_one_or_none()
            if run_row is not None:
                run_row.status = "failed"
                run_row.error_message = str(exc)
                run_row.completed_at = datetime.now(UTC)
                await session.commit()
        raise

    async with session_factory() as session:
        run_row = (
            await session.execute(select(HuntRun).where(HuntRun.id == run_id))
        ).scalar_one_or_none()
        if run_row is not None:
            run_row.status = "completed"
            run_row.collected_count = final_state.get("collected_count", 0)
            run_row.deduplicated_count = final_state.get("deduplicated_count", 0)
            run_row.filtered_count = final_state.get("filtered_count", 0)
            run_row.approved_count = final_state.get("approved_count", 0)
            run_row.notified_count = final_state.get("notified_count", 0)
            run_row.discarded_jobs = [
                {"url": item.url, "stage": item.stage, "reason": item.reason}
                for item in final_state.get("discarded_jobs", [])
            ]
            run_row.completed_at = datetime.now(UTC)
            await session.commit()

    return final_state
