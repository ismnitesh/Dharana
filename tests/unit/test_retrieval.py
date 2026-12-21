from datetime import UTC, datetime, timedelta

from dharana.mcp.server import compact_results
from dharana.retrieval.service import reciprocal_ranks, visible


def test_rank_fusion() -> None:
    scores = reciprocal_ranks([["first", "shared", "shared"], ["shared", "last"], []])
    assert scores["shared"] == 1 / 62 + 1 / 61
    assert scores["shared"] > scores["first"] > scores["last"]


def test_half_open_intervals() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = start + timedelta(days=1)
    assert visible(start, end, start)
    assert not visible(start, end, end)
    assert not visible(start, None, start - timedelta(seconds=1))
    assert visible(start, None, end)


def test_search_ceiling_counts_both_mcp_copies() -> None:
    hits = [
        dict(fact_id=str(i), fact="字" * 12000, source_agent="demo", episode_id="one")
        for i in range(15)
    ]
    result = compact_results(hits, 15)
    assert len(result.model_dump_json(by_alias=True).encode()) <= 10000
    payload = result.structuredContent
    assert payload and payload["truncated"] and payload["next_hint"]
    assert (
        payload["total_matched"] == 15 and payload["results"][0]["episode_id"] == "one"
    )
    assert payload["results"][0]["fact"]


def test_bm25_rewards_rare_terms_and_normalizes_length() -> None:
    from dharana.graph.search import bm25

    assert bm25(
        "rust compiler",
        ["compiler", "rust compiler verbose notes", "rust compiler", "compiler"],
    )[:2] == [2, 1]
