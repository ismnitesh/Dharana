import json
import os
from time import perf_counter
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from redis import Redis

from tests.conftest import Identity, rpc

pytestmark = [pytest.mark.storage, pytest.mark.anyio]


async def test_memory_flow(client: AsyncClient, identity: Identity) -> None:
    assert (await client.get("/readyz")).status_code == 200
    project = "test-" + uuid4().hex
    headers = identity.headers(sub=project)

    async def call(
        name: str, args: dict[str, Any], *, other: bool = False
    ) -> dict[str, Any]:
        response = await rpc(
            client,
            identity.headers(sub="other") if other else headers,
            "tools/call",
            name=name,
            arguments=args,
        )
        assert response.status_code == 200
        result = response.json()["result"]
        return dict(result["structuredContent"])

    args = dict(
        project=project,
        title="A decision",
        content="password=fake-value",
        memory_type="decision",
        tags=["one"],
    )
    receipt = await call("record_memory", args)
    assert receipt["status"] == "queued" and receipt["redactions_applied"] == 1
    lookup = {"episode_id": receipt["episode_id"]}
    assert (await call("record_memory", args))["status"] == "duplicate"
    with Redis.from_url(
        os.environ["DHARANA_TEST_REDIS_URL"], decode_responses=True
    ) as redis:
        events = [
            fields
            for _, fields in redis.xrange("dharana:ingest")
            if fields["episode_id"] == receipt["episode_id"]
        ]
        assert events == [dict(owner_id=project, **lookup)]
    assert (await call("get_episode", lookup, other=True))["error_code"] == "NOT_FOUND"
    episode = await call("get_episode", lookup)
    assert episode["content"] == "password=[REDACTED:CREDENTIAL]"
    assert episode["project"] == project
    timeline = {"project": project}
    assert (await call("get_project_timeline", timeline, other=True))["episodes"] == []
    assert (await call("get_project_timeline", timeline))["episodes"][0][
        "title"
    ] == "A decision"
    assert (
        await call("get_project_timeline", dict(timeline, memory_types=["bug_fix"]))
    )["episodes"] == []
    large = await call("record_memory", dict(args, content="字" * 12000))
    hit = await call("get_episode", {"episode_id": large["episode_id"]})
    assert (
        hit["truncated"] and len(json.dumps(hit, ensure_ascii=False).encode()) <= 16000
    )


async def test_write_latency(client: AsyncClient, identity: Identity) -> None:
    project = "benchmark-" + uuid4().hex
    headers = identity.headers(sub=project)
    timings = []
    for i in range(21):
        start = perf_counter()
        res = await rpc(
            client,
            headers,
            "tools/call",
            name="record_memory",
            arguments=dict(
                project=project,
                title="Benchmark",
                content=f"decision {i}",
                memory_type="decision",
            ),
        )
        timings.append((perf_counter() - start) * 1000)
        assert res.json()["result"]["structuredContent"]["status"] == "queued"
    print(f"20 warm writes p95 {sorted(timings[1:])[18]:.1f} ms")


async def test_publish_retry(
    client: AsyncClient, identity: Identity, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dharana.mcp import server

    async def offline(*args: Any) -> None:
        raise ConnectionError("private exception text")

    project = "retry-" + uuid4().hex
    args = dict(
        project=project,
        title="Retry",
        content="retry this",
        memory_type="command",
        idempotency_key="example",
    )

    async def submit() -> dict[str, Any]:
        response = await rpc(
            client,
            identity.headers(),
            "tools/call",
            name="record_memory",
            arguments=args,
        )
        assert "private exception text" not in response.text
        return dict(response.json()["result"]["structuredContent"])

    with monkeypatch.context() as patch:
        patch.setattr(server, "enqueue", offline)
        assert (await submit())["error_code"] == "UNAVAILABLE"
    recovered = await submit()
    assert recovered["status"] == "duplicate"
    with Redis.from_url(
        os.environ["DHARANA_TEST_REDIS_URL"], decode_responses=True
    ) as redis:
        assert redis.hexists("dharana:published", recovered["episode_id"])
