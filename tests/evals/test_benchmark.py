"""Repeatable MCP retrieval benchmark on versioned engineering decisions."""

import json
from math import ceil
from statistics import mean
from time import perf_counter

import pytest
from httpx import AsyncClient

from tests.conftest import Identity, rpc
from tests.retrieval_data import Corpus

SERVICES = (
    "billing checkout ledger payments shipping support reports catalog "
    "inventory sessions analytics scheduler archive notifications search"
).split()
CHANGES = [("database", "SQLite", "PostgreSQL"), ("queue", "RabbitMQ", "Kafka")]


@pytest.mark.anyio
@pytest.mark.storage
async def test_benchmark(
    client: AsyncClient, identity: Identity, corpus: Corpus
) -> None:
    cases = []
    for service in SERVICES:
        for role, old, new in CHANGES:
            past = await corpus.add(
                "platform",
                service,
                f"{service} {role} uses {old}",
                end="2025-02-01",
                agent="agy",
            )
            current = await corpus.add(
                "platform",
                service,
                f"{service} {role} uses {new}",
                start="2025-02-01",
                agent="codex",
            )
            cases.append((f"{role} for {service}", past, current))
    headers = identity.headers(sub=corpus.owner)
    elapsed = []
    budgets = []
    recalled = correct = 0
    for query, past, current in cases:
        for historical in (True, False):
            args = dict(project="platform", query=query)
            if historical:
                args["as_of"] = "2025-01-15T00:00:00Z"
            start = perf_counter()
            res = await rpc(
                client, headers, "tools/call", name="search_memory", arguments=args
            )
            elapsed.append((perf_counter() - start) * 1000)
            result = res.json()["result"]
            assert not result["isError"], result
            budgets.append(
                ceil(len(json.dumps(result, separators=(",", ":")).encode()) / 4)
            )
            ids = [hit["episode_id"] for hit in result["structuredContent"]["results"]]
            expected, excluded = (past, current) if historical else (current, past)
            recalled += expected in ids[:5]
            correct += expected in ids and excluded not in ids
    n = len(elapsed)
    p95 = sorted(elapsed)[ceil(n * 0.95) - 1]
    print(
        f"60 episodes, {n} queries: Recall@5={recalled / n:.1%}, "
        f"temporal={correct / n:.1%}, p95={p95:.1f}ms, "
        f"avg={mean(budgets):.0f} tokens"
    )
    assert recalled / n > 0.85 and correct / n > 0.95 and mean(budgets) < 800
    assert p95 < 400
