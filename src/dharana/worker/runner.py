"""Redis Streams consumer for committed redacted episodes."""

import asyncio
import os
from datetime import datetime
from typing import Protocol
from uuid import uuid4

from graphiti_core import Graphiti
from redis.asyncio import Redis
from redis.exceptions import ResponseError
from sqlalchemy import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from dharana.config import WorkerSettings
from dharana.db import repositories as db
from dharana.graph.engine import GraphEngine, graph_driver

STREAM = "dharana:ingest"
GROUP = "dharana:workers"
DLQ = "dharana:ingest:dlq"

# Only the delivery that still has a pending entry may emit a dead letter.
_DEAD_LETTER = """
if #redis.call('XPENDING',KEYS[1],ARGV[1],ARGV[2],ARGV[2],1) > 0 then
  redis.call('XADD',KEYS[2],'*','message_id',ARGV[2],'owner_id',ARGV[3],
             'episode_id',ARGV[4],'reason','extraction_failed')
  return redis.call('XACK',KEYS[1],ARGV[1],ARGV[2])
end
return 0
"""


class Indexer(Protocol):
    async def index(
        self,
        *,
        owner_id: str,
        project: str,
        episode_id: str,
        title: str,
        content: str,
        created_at: datetime,
    ) -> None: ...


class Worker:
    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        redis: Redis,
        engine: Indexer,
        *,
        limit: int,
        backoff: float = 1,
        idle_ms: int = 300000,
    ):
        self.sessions = sessions
        self.redis = redis
        self.engine = engine
        self.limit = limit
        self.slots = asyncio.Semaphore(limit)
        self.backoff = backoff
        self.idle_ms = idle_ms
        self.consumer = str(uuid4())
        self.cursor = "0-0"

    async def start(self) -> None:
        try:
            await self.redis.xgroup_create(STREAM, GROUP, id="0-0", mkstream=True)
        except ResponseError as exc:
            if not str(exc).startswith("BUSYGROUP"):
                raise

    async def poll(self) -> None:
        claimed = await self.redis.xautoclaim(
            STREAM,
            GROUP,
            self.consumer,
            self.idle_ms,
            start_id=self.cursor,
            count=self.limit,
        )
        self.cursor = claimed[0]
        jobs = claimed[1]
        if not jobs:
            batches = await self.redis.xreadgroup(
                GROUP, self.consumer, {STREAM: ">"}, count=self.limit, block=1000
            )
            # redis-py supports RESP2 lists and RESP3 mappings.
            if isinstance(batches, dict):
                jobs = batches.get(STREAM, [])
            else:
                jobs = batches[0][1] if batches else []
        async with asyncio.TaskGroup() as tasks:
            for message_id, fields in jobs:
                tasks.create_task(self.handle(message_id, fields))

    async def handle(self, message_id: str, fields: dict[str, str]) -> None:
        async with self.slots:
            owner = fields.get("owner_id")
            episode = fields.get("episode_id")
            if owner and episode and await self.process(owner, episode):
                await self.redis.eval(
                    _DEAD_LETTER, 2, STREAM, DLQ, GROUP, message_id, owner, episode
                )
            else:
                await self.redis.xack(STREAM, GROUP, message_id)

    async def process(self, owner: str, episode: str) -> bool:
        """Return True only for a failed episode. Never acknowledge a DB failure."""
        async with self.sessions.begin() as session:
            await db.claim_episode(session, owner_id=owner, episode_id=episode)
        async with self.sessions.begin() as session:
            project = await db.lock_project(session, owner_id=owner, episode_id=episode)
            if project is None:
                return False
            row = await db.get_episode(session, owner_id=owner, episode_id=episode)
            if row is None or row.status != "processing":
                return row is not None and row.status == "failed"
            for attempt in range(3):
                try:
                    async with asyncio.timeout(60):
                        await self.engine.index(
                            owner_id=owner,
                            project=project,
                            episode_id=episode,
                            title=row.title,
                            content=row.raw_content_redacted,
                            created_at=row.created_at,
                        )
                    failed = False
                    break
                except Exception:
                    if attempt < 2:
                        await asyncio.sleep(self.backoff * 2**attempt)
            else:
                failed = True
            await db.finish_episode(
                session, owner_id=owner, episode_id=episode, failed=failed
            )
            return failed


def worker_database(config: WorkerSettings) -> AsyncEngine:
    return create_async_engine(
        make_url(str(config.postgres_url)).set(drivername="postgresql+asyncpg"),
        hide_parameters=True,
        pool_size=config.semaphore_limit,
        max_overflow=0,
    )


async def main() -> None:
    config = WorkerSettings()
    os.environ["GRAPHITI_TELEMETRY_ENABLED"] = "false"
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "Configure the extraction provider before starting the worker"
        )
    driver = graph_driver(str(config.falkordb_url))
    sql = worker_database(config)
    redis = Redis.from_url(str(config.redis_url), decode_responses=True)
    try:
        worker = Worker(
            async_sessionmaker(sql),
            redis,
            GraphEngine(Graphiti(graph_driver=driver)),
            limit=config.semaphore_limit,
        )
        await worker.start()
        while True:
            await worker.poll()
    finally:
        await redis.aclose()
        await sql.dispose()
        await driver.close()


if __name__ == "__main__":
    asyncio.run(main())
