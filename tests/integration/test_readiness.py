"""Concurrent signed requests against disposable storage."""

import asyncio
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tests.conftest import Identity, rpc
from tests.retrieval_data import Corpus


@pytest.mark.anyio
@pytest.mark.storage
async def test_concurrent_tenants(
    client: AsyncClient, identity: Identity, corpus: Corpus
) -> None:
    owners = [uuid4().hex for _ in range(8)]
    project = "shared-slug"
    indexed = [
        await corpus.add(project, "database", f"Database uses engine{i}", owner=owner)
        for i, owner in enumerate(owners)
    ]
    headers = [identity.headers(sub=owner) for owner in owners]

    async def call(i: int, name: str, **arguments: Any) -> dict[str, Any]:
        response = await rpc(
            client, headers[i], "tools/call", name=name, arguments=arguments
        )
        assert response.status_code == 200
        result = response.json()["result"]
        payload = dict(result["structuredContent"])
        if result["isError"]:
            assert payload["error_code"] == "NOT_FOUND"
        return payload

    async def write(i: int) -> str:
        data = await call(
            i,
            "record_memory",
            project=project,
            title="Checkout",
            memory_type="decision",
            content=f"tenant {i}",
            idempotency_key="same-key",
        )
        assert data["status"] in {"queued", "duplicate"}
        return str(data["episode_id"])

    ids = await asyncio.gather(
        *(write(i) for _ in range(3) for i in range(len(owners)))
    )
    assert len(set(ids)) == len(owners)
    assert ids[:8] == ids[8:16] == ids[16:]

    async def verify(i: int) -> None:
        other = (i + 1) % len(owners)
        own, foreign, timeline, search = await asyncio.gather(
            call(i, "get_episode", episode_id=ids[i]),
            call(i, "get_episode", episode_id=ids[other]),
            call(i, "get_project_timeline", project=project),
            call(i, "search_memory", project=project, query="database"),
        )
        assert own["content"] == f"tenant {i}"
        assert foreign["error_code"] == "NOT_FOUND"
        assert {e["episode_id"] for e in timeline["episodes"]} == {indexed[i], ids[i]}
        assert [e["episode_id"] for e in search["results"]] == [indexed[i]]

    await asyncio.gather(*(verify(i) for i in range(len(owners))))


@pytest.mark.anyio
@pytest.mark.storage
async def test_restored_access(client: AsyncClient, identity: Identity) -> None:
    import os

    from redis.asyncio import Redis

    if os.getenv("DHARANA_RESTORE_PROBE") != "synthetic-only":
        pytest.skip("Only run in the disposable recovery drill")
    async with Redis.from_url(
        os.environ["DHARANA_TEST_REDIS_URL"], decode_responses=True
    ) as queue:
        entries = await queue.xrange("dharana:ingest")
    assert entries and len(entries) == 8
    for index, (_, fields) in enumerate(entries):
        assert fields
        headers = identity.headers(sub=fields["owner_id"])
        res = await rpc(
            client,
            headers,
            "tools/call",
            name="get_episode",
            arguments={"episode_id": fields["episode_id"]},
        )
        content = res.json()["result"]["structuredContent"]["content"]
        assert content.startswith("tenant ")
        other = entries[index - 1][1]
        assert other
        denied = await rpc(
            client,
            headers,
            "tools/call",
            name="get_episode",
            arguments={"episode_id": other["episode_id"]},
        )
        assert denied.json()["result"]["structuredContent"]["error_code"] == "NOT_FOUND"
        found = await rpc(
            client,
            headers,
            "tools/call",
            name="search_memory",
            arguments={"project": "shared-slug", "query": "database"},
        )
        hits = found.json()["result"]["structuredContent"]["results"]
        assert [h["fact"] for h in hits] == [
            "Database uses engine" + content.split()[-1]
        ]
