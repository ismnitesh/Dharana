import asyncio
import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
import pytest_asyncio
from redis.asyncio import Redis
from redis.typing import FieldT
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from dharana.db.repositories import get_episode, record_memory
from dharana.graph.engine import GraphEngine
from dharana.worker import runner

pytestmark = pytest.mark.asyncio
Sessions = async_sessionmaker[AsyncSession]


@pytest_asyncio.fixture
async def stores(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[Sessions, Redis]]:
    pg = os.getenv("DHARANA_TEST_POSTGRES_URL")
    url = os.getenv("DHARANA_TEST_REDIS_URL")
    if not pg or not url:
        pytest.skip("Requires test PostgreSQL and Redis")
    engine = create_async_engine(pg)
    redis = Redis.from_url(url, decode_responses=True)
    stream = f"test:{uuid4()}"
    monkeypatch.setattr(runner, "STREAM", stream)
    monkeypatch.setattr(runner, "DLQ", stream + ":failed")
    try:
        yield async_sessionmaker(engine), redis
    finally:
        await redis.aclose()
        await engine.dispose()


async def seed(sessions: Sessions, owner: str) -> str:
    async with sessions.begin() as session:
        receipt = await record_memory(
            session,
            owner_id=owner,
            project="core",
            title="decision",
            content="password=fake",
            memory_type="decision",
        )
        return receipt.episode_id


async def test_worker_retries_recovers_and_skips_replay(
    stores: tuple[Sessions, Redis],
) -> None:
    sessions, redis = stores
    owner = str(uuid4())
    episode = await seed(sessions, owner)
    graph = AsyncMock(spec=GraphEngine)
    worker = runner.Worker(sessions, redis, graph, limit=1, backoff=0, idle_ms=1)
    await worker.start()
    fields: dict[FieldT, FieldT] = {"owner_id": owner, "episode_id": episode}
    await redis.xadd(runner.STREAM, fields)
    await redis.xreadgroup(runner.GROUP, "abandoned", {runner.STREAM: ">"}, count=1)
    await asyncio.sleep(0.02)

    extraction_times = []

    async def inspect(**kwargs: object) -> None:
        assert kwargs["owner_id"] == owner and kwargs["project"] == "core"
        assert "fake" not in str(kwargs["content"])
        async with sessions() as session:
            row = await get_episode(session, owner_id=owner, episode_id=episode)
            assert row and row.status == "processing"
            extraction_times.append(
                await session.scalar(select(func.clock_timestamp()))
            )
        if graph.index.await_count == 1:
            raise TimeoutError

    graph.index.side_effect = inspect
    await worker.poll()
    await redis.xadd(runner.STREAM, fields)
    await worker.poll()
    assert graph.index.await_count == 2
    async with sessions() as session:
        row = await get_episode(session, owner_id=owner, episode_id=episode)
        assert row and row.status == "indexed" and row.processed_at
        assert extraction_times[-1] is not None
        assert row.processed_at >= extraction_times[-1]
    assert (await redis.xpending(runner.STREAM, runner.GROUP))["pending"] == 0


async def test_failure_and_tenant_isolation(stores: tuple[Sessions, Redis]) -> None:
    sessions, redis = stores
    owner = str(uuid4())
    episode = await seed(sessions, owner)
    graph = AsyncMock(spec=GraphEngine)
    graph.index.side_effect = RuntimeError("sensitive details")
    worker = runner.Worker(sessions, redis, graph, limit=1, backoff=0)
    await worker.start()
    await redis.xadd(runner.STREAM, dict(owner_id="forged", episode_id=episode))
    await worker.poll()
    graph.index.assert_not_awaited()
    async with sessions() as session:
        row = await get_episode(session, owner_id=owner, episode_id=episode)
        assert row and row.status == "queued"
    await redis.xadd(runner.STREAM, dict(owner_id=owner, episode_id=episode))
    await worker.poll()
    assert graph.index.await_count == 3
    async with sessions() as session:
        row = await get_episode(session, owner_id=owner, episode_id=episode)
        assert (
            row and row.status == "failed" and row.error_message == "extraction_failed"
        )
    failed = await redis.xrange(runner.DLQ)
    assert failed and len(failed) == 1
    payload = failed[0][1]
    assert payload and payload["episode_id"] == episode
    assert "sensitive" not in str(failed)
    assert (await redis.xpending(runner.STREAM, runner.GROUP))["pending"] == 0


async def test_concurrency_limit_and_same_project_serialization(
    stores: tuple[Sessions, Redis],
) -> None:
    sessions, redis = stores
    graph = AsyncMock(spec=GraphEngine)
    worker = runner.Worker(sessions, redis, graph, limit=2, backoff=0)
    await worker.start()
    owners = [str(uuid4()) for _ in range(3)]
    active: set[str] = set()
    overlap = []
    sizes = []

    async def observe(*, owner_id: str, **kwargs: object) -> None:
        if owner_id in active:
            overlap.append(owner_id)
        active.add(owner_id)
        sizes.append(len(active))
        await asyncio.sleep(0.05)
        active.discard(owner_id)

    graph.index.side_effect = observe
    for i, owner in enumerate([*owners, owners[-1]]):
        async with sessions.begin() as session:
            row = await record_memory(
                session,
                owner_id=owner,
                project="core",
                title="test",
                content=f"example {i}",
                memory_type="architecture",
            )
        await redis.xadd(
            runner.STREAM, {"owner_id": owner, "episode_id": row.episode_id}
        )
    await worker.poll()
    assert graph.index.await_count == 2
    await worker.poll()
    assert graph.index.await_count == 4
    assert not overlap and max(sizes) == 2


async def test_worker_pool_capacity(monkeypatch: pytest.MonkeyPatch) -> None:
    from dharana.config import WorkerSettings

    url = os.getenv("DHARANA_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Requires disposable PostgreSQL")
    monkeypatch.setenv("DHARANA_POSTGRES_URL", url)
    monkeypatch.setenv("DHARANA_REDIS_URL", "redis://localhost")
    monkeypatch.setenv("DHARANA_FALKORDB_URL", "redis://localhost")
    monkeypatch.setenv("DHARANA_SEMAPHORE_LIMIT", "32")
    settings = WorkerSettings()
    pool = runner.worker_database(settings)
    from contextlib import AsyncExitStack

    try:
        async with AsyncExitStack() as connections:
            async with asyncio.timeout(15):
                for _ in range(settings.semaphore_limit):
                    await connections.enter_async_context(pool.connect())
    finally:
        await pool.dispose()
