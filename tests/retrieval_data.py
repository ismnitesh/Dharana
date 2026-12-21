"""Seed real storage with deterministic, offline Graphiti embeddings."""

from datetime import UTC, datetime
from hashlib import sha256
from uuid import uuid4

from graphiti_core.edges import EntityEdge
from graphiti_core.nodes import EntityNode
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dharana.db import repositories as db
from dharana.graph.engine import GroupDriver, group_id


async def embed(text: str) -> list[float]:
    vector = [0.0] * 1024
    for word in text.lower().split():
        index = int.from_bytes(sha256(word.encode()).digest()[:2]) % 1024
        vector[index] += 1
    return vector


class Corpus:
    def __init__(self, sessions: async_sessionmaker[AsyncSession], driver: GroupDriver):
        self.sessions = sessions
        self.driver = driver
        self.owner = str(uuid4())
        self.nodes: dict[tuple[str, str], EntityNode] = {}

    async def add(
        self,
        project: str,
        subject: str,
        fact: str,
        *,
        kind: str = "decision",
        start: str = "2025-01-01",
        end: str | None = None,
        owner: str | None = None,
        agent: str = "fixture",
    ) -> str:
        owner = owner or self.owner
        async with self.sessions.begin() as session:
            receipt = await db.record_memory(
                session,
                owner_id=owner,
                project=project,
                title=subject,
                content=fact,
                memory_type=kind,
                source_agent=agent,
            )
            key = receipt.episode_id
            await db.claim_episode(session, owner_id=owner, episode_id=key)
            await db.finish_episode(
                session, owner_id=owner, episode_id=key, failed=False
            )
        group = group_id(owner, project)
        await self.driver.prepare(group)
        driver = self.driver.clone(group)
        target = fact.split()[-1]
        for name in (subject, target):
            if (group, name) not in self.nodes:
                node = EntityNode(
                    name=name, group_id=group, name_embedding=await embed(name)
                )
                await driver.entity_node_ops.save(driver, node)
                self.nodes[group, name] = node
        when = datetime.fromisoformat(start).replace(tzinfo=UTC)
        edge = EntityEdge(
            group_id=group,
            source_node_uuid=self.nodes[group, subject].uuid,
            target_node_uuid=self.nodes[group, target].uuid,
            name="USES",
            fact=fact,
            fact_embedding=await embed(fact),
            created_at=when,
            valid_at=when,
            invalid_at=datetime.fromisoformat(end).replace(tzinfo=UTC) if end else None,
            episodes=[key],
        )
        await driver.entity_edge_ops.save(driver, edge)
        return key
