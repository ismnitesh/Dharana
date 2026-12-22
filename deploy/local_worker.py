"""Test-only verbatim facts for a private, provider-free Compose project."""

import asyncio
from datetime import datetime
from uuid import NAMESPACE_URL, uuid5

from graphiti_core.edges import EntityEdge
from graphiti_core.nodes import EntityNode
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import async_sessionmaker

from dharana.config import WorkerSettings
from dharana.dlp.redactor import redact
from dharana.graph.engine import GroupDriver, graph_driver, group_id
from dharana.worker.runner import Worker, worker_database


class OfflineIndex:
    def __init__(self, driver: GroupDriver):
        self.driver = driver

    async def index(
        self,
        *,
        owner_id: str,
        project: str,
        episode_id: str,
        title: str,
        content: str,
        created_at: datetime,
    ) -> None:
        group = group_id(owner_id, project)
        await self.driver.prepare(group)
        scoped = self.driver.clone(group)
        prefix = f"{group}/{episode_id}/"
        source = EntityNode(
            uuid=str(uuid5(NAMESPACE_URL, prefix + "title")),
            group_id=group,
            name=redact(title)[0],
        )
        target = EntityNode(
            uuid=str(uuid5(NAMESPACE_URL, prefix + "episode")),
            group_id=group,
            name=episode_id,
        )
        for node in (source, target):
            await scoped.entity_node_ops.save(scoped, node)
        edge = EntityEdge(
            uuid=str(uuid5(NAMESPACE_URL, prefix + "fact")),
            group_id=group,
            source_node_uuid=source.uuid,
            target_node_uuid=target.uuid,
            name="RECORDED",
            fact=redact(content)[0],
            episodes=[episode_id],
            created_at=created_at,
            valid_at=created_at,
        )
        await scoped.entity_edge_ops.save(scoped, edge)


async def main() -> None:
    config = WorkerSettings(semaphore_limit=1)
    sql = worker_database(config)
    redis = Redis.from_url(str(config.redis_url), decode_responses=True)
    driver = graph_driver(str(config.falkordb_url))
    try:
        worker = Worker(async_sessionmaker(sql), redis, OfflineIndex(driver), limit=1)
        await worker.start()
        while True:
            await worker.poll()
    finally:
        await redis.aclose()
        await sql.dispose()
        await driver.close()


if __name__ == "__main__":
    asyncio.run(main())
