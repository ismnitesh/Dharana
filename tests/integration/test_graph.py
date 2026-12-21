"""Actual Graphiti resolution and FalkorDB storage, deterministic AI responses."""

import os
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from graphiti_core import Graphiti
from graphiti_core.cross_encoder.client import CrossEncoderClient
from graphiti_core.embedder.client import EmbedderClient
from graphiti_core.llm_client.llm_runtime import LLMRuntime

from dharana.graph.engine import GraphEngine, graph_driver, group_id


async def respond(
    prompt_name: str, context: dict[str, Any], **kwargs: Any
) -> dict[str, Any]:
    text = context.get("episode_content", "")
    database = "PostgreSQL" if "PostgreSQL" in text else "SQLite"
    if prompt_name == "extract_nodes.extract_text":
        return {
            "extracted_entities": [
                {"name": n, "entity_type_id": 0} for n in ("Dharana", database)
            ]
        }
    if prompt_name == "extract_edges.edge":
        return {
            "edges": [
                dict(
                    source_entity_name="Dharana",
                    target_entity_name=database,
                    relation_type="USES_DATABASE",
                    fact=f"Dharana uses {database}",
                    valid_at=context["reference_time"].isoformat(),
                )
            ]
        }
    if prompt_name == "dedupe_edges.resolve_edge":
        candidates = context["existing_edges"] + context["edge_invalidation_candidates"]
        return {
            "duplicate_facts": [],
            "contradicted_facts": [
                e["idx"]
                for e in candidates
                if "SQLite" in e["fact"] and "PostgreSQL" in context["new_edge"]
            ],
        }
    if "summar" in prompt_name:
        return {"summaries": []}
    if prompt_name == "dedupe_nodes.nodes":
        return {"entity_resolutions": []}
    raise AssertionError(prompt_name)


@pytest.mark.asyncio
async def test_temporal_reconciliation() -> None:
    url = os.getenv("DHARANA_TEST_FALKORDB_URL")
    if not url:
        pytest.skip("requires disposable FalkorDB")
    runtime = MagicMock(spec=LLMRuntime)
    runtime.client.max_tokens = 8192
    runtime.complete.side_effect = respond
    embedder = MagicMock(spec=EmbedderClient)
    embedder.create.return_value = [0.1] * 1024
    embedder.create_batch.side_effect = lambda values: [[0.1] * 1024 for _ in values]
    ranker = MagicMock(spec=CrossEncoderClient)
    ranker.rank.side_effect = lambda query, passages: [(v, 1.0) for v in passages]
    driver = graph_driver(url)
    graph = Graphiti(
        graph_driver=driver,
        llm_runtime=runtime,
        embedder=embedder,
        cross_encoder=ranker,
    )
    engine = GraphEngine(graph)
    owner = str(uuid4())
    group = group_id(owner, "demo")
    ids = [str(uuid4()), str(uuid4())]
    start = datetime(2026, 1, 1, tzinfo=UTC)
    try:
        for i, database in enumerate(["SQLite", "PostgreSQL"]):
            await engine.index(
                owner_id=owner,
                project="demo",
                episode_id=ids[i],
                title="Database",
                content=f"Dharana uses {database}",
                created_at=start + timedelta(days=i),
            )
        calls = runtime.complete.await_count
        await engine.index(
            owner_id=owner,
            project="demo",
            episode_id=ids[1],
            title="Database",
            content="Dharana uses PostgreSQL",
            created_at=start + timedelta(days=1),
        )
        assert runtime.complete.await_count == calls
        scoped = driver.clone(database=group)
        rows, _, _ = await scoped.execute_query(
            "MATCH ()-[r:RELATES_TO]->() WHERE r.group_id=$group "
            "RETURN r.fact AS fact, r.invalid_at AS ended, r.episodes AS sources",
            group=group,
        )
        assert len(rows) == 2, rows
        old, new = sorted(rows, key=lambda r: "PostgreSQL" in r["fact"])
        assert datetime.fromisoformat(old["ended"]) == start + timedelta(days=1)
        assert new["ended"] is None
        assert ids[0] in old["sources"] and ids[1] in new["sources"]
    finally:
        await driver.close()
