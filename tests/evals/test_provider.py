"""Optional synthetic provider check. No real user input."""

import os

import pytest


def test_provider_requires_explicit_consent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DHARANA_RUN_PROVIDER", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-placeholder")  # gitleaks:allow
    assert not provider_enabled()


def provider_enabled() -> bool:
    return os.getenv("DHARANA_RUN_PROVIDER") == "synthetic-only" and bool(
        os.getenv("OPENAI_API_KEY")
    )


@pytest.mark.asyncio
async def test_synthetic_extraction_and_vector_recall(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if not provider_enabled():
        pytest.skip("Requires explicit paid provider opt-in and disposable FalkorDB")
    from datetime import UTC, datetime
    from urllib.parse import urlsplit
    from uuid import uuid4

    monkeypatch.setenv("GRAPHITI_TELEMETRY_ENABLED", "false")
    from graphiti_core import Graphiti
    from graphiti_core.search.search_filters import SearchFilters
    from graphiti_core.search.search_utils import edge_similarity_search

    from dharana.graph.engine import GraphEngine, graph_driver, group_id

    url = os.environ["DHARANA_TEST_FALKORDB_URL"]
    if urlsplit(url).hostname != "127.0.0.1":
        pytest.fail("Use a disposable loopback graph")
    driver = graph_driver(url)
    graph = Graphiti(graph_driver=driver)
    owner, episode = str(uuid4()), str(uuid4())
    group = group_id(owner, "synthetic")
    try:
        await GraphEngine(graph).index(
            owner_id=owner,
            project="synthetic",
            episode_id=episode,
            title="Synthetic storage decision",
            content="The Quartz billing demo stores invoices in PostgreSQL.",
            created_at=datetime.now(UTC),
        )
        vector = await graph.embedder.create(
            input_data=["Where does Quartz keep bills?"]
        )
        assert vector and any(vector)
        hits = await edge_similarity_search(
            driver.clone(group), vector, SearchFilters(), [group], limit=5
        )
        assert any(
            e.group_id == group
            and episode in e.episodes
            and "postgres" in e.fact.lower()
            for e in hits
        )
    finally:
        await graph.close()  # type: ignore[no-untyped-call]
