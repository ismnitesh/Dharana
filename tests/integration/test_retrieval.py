from datetime import datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from dharana.db.models import AuditEvent
from tests.conftest import Identity, rpc
from tests.retrieval_data import Corpus

pytestmark = [pytest.mark.anyio, pytest.mark.storage]


async def test_retrieval_and_audit(
    client: AsyncClient, identity: Identity, corpus: Corpus
) -> None:
    owner = corpus.owner
    episode = await corpus.add(
        "core", "compiler", "Compiler uses Rust", kind="decision"
    )
    await corpus.add("other", "compiler", "Compiler runs nightly", kind="command")
    await corpus.add("core", "compiler", "Compiler uses Go", owner="bob-" + owner)

    async def call(name: str, who: str = owner, **args: Any) -> dict[str, Any]:
        res = await rpc(
            client, identity.headers(sub=who), "tools/call", name=name, arguments=args
        )
        assert res.status_code == 200
        return dict(res.json()["result"]["structuredContent"])

    search = "search_memory"
    scoped = await call(search, query="compiler", project="core")
    hit = scoped["results"][0]
    assert hit["episode_id"] == episode and hit["project"] == "core"
    assert hit["source_agent"] == "fixture" and hit["memory_type"] == "decision"
    assert (await call(search, query="compiler"))["total_matched"] == 2
    assert (await call(search, query="compiler", memory_types=["command"]))[
        "total_matched"
    ] == 1
    assert (await call(search, query="compiler", limit=1))["truncated"]
    assert (await call(search, "bob-" + owner, query="compiler"))["results"][0][
        "fact"
    ] == "Compiler uses Go"
    change = {"fact_id": hit["fact_id"], "reason": "PASSWORD=fiction"}
    assert (await call("invalidate_fact", "bob-" + owner, **change))[
        "error_code"
    ] == "NOT_FOUND"
    end = "2025-04-01T00:00:00Z"
    first = await call("invalidate_fact", **change, invalid_at=end)
    assert first["status"] == "invalidated"
    assert await call("invalidate_fact", **change) == first
    assert (await call(search, query="compiler", project="core"))["results"] == []
    assert (await call(search, query="compiler", project="core", as_of=end))[
        "results"
    ] == []
    historical = await call(
        search, query="compiler", project="core", as_of="2025-03-01T00:00:00Z"
    )
    assert historical["results"][0]["episode_id"] == episode
    async with corpus.sessions() as session:
        audit = (
            await session.scalars(
                select(AuditEvent).where(
                    AuditEvent.owner_id == owner,
                    AuditEvent.tool_name == "invalidate_fact",
                )
            )
        ).one()
        assert (
            audit.actor_client_id == "fixture" and audit.resource_id == hit["fact_id"]
        )
        assert audit.invalid_at == datetime.fromisoformat(end)
        assert audit.reason_redacted == "PASSWORD=[REDACTED:CREDENTIAL]"


async def test_failed_projection_and_embedding_privacy(
    corpus: Corpus, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dharana.graph.search import ProjectGraph
    from dharana.retrieval.service import Retrieval
    from tests.retrieval_data import embed

    seen = []

    async def checked(query: str) -> list[float]:
        seen.append(query)
        return await embed(query)

    async def fail(*args: Any) -> None:
        raise RuntimeError("offline")

    service = Retrieval(corpus.sessions, "unused", None, checked)
    service.driver = corpus.driver
    await corpus.add("core", "compiler", "Compiler uses Rust")

    async def lookup() -> list[dict[str, Any]]:
        return await service.search(
            corpus.owner, "compiler PASSWORD=fiction", "core", None, None
        )

    hit = (await lookup())[0]
    assert seen == ["compiler PASSWORD=[REDACTED:CREDENTIAL]"]
    ref = hit["fact_id"]
    with monkeypatch.context() as patch:
        patch.setattr(ProjectGraph, "expire", fail)
        with pytest.raises(RuntimeError, match="offline"):
            await service.invalidate(corpus.owner, "fixture", ref, "obsolete", None)
    assert await lookup() == []
    cutoff = await service.invalidate(corpus.owner, "fixture", ref, "retry", None)
    edge = await service.graph(corpus.owner, "core").edge(ref.split("/")[1])
    assert edge and cutoff and edge.invalid_at == cutoff
