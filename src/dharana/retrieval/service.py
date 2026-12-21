"""Rank and verify graph facts against the caller's indexed episodes."""

import asyncio
from collections import defaultdict
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from time import monotonic
from typing import Any
from uuid import UUID

from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dharana.db import repositories as db
from dharana.db.models import AuditEvent
from dharana.dlp.redactor import redact
from dharana.graph.engine import GroupDriver, graph_driver
from dharana.graph.search import ProjectGraph

Embed = Callable[[str], Coroutine[Any, Any, list[float]]]


def reciprocal_ranks(rankings: list[list[str]]) -> dict[str, float]:
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, key in enumerate(dict.fromkeys(ranking), 1):
            scores[key] += 1 / (60 + rank)
    return scores


def visible(start: datetime, end: datetime | None, at: datetime) -> bool:
    return start <= at and (end is None or at < end)


def timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class Retrieval:
    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        url: str,
        key: str | None,
        embed: Embed | None = None,
    ):
        self.sessions = sessions
        self.url = url
        self.driver: GroupDriver | None = None
        self.capacity = asyncio.Semaphore(6)
        self.provider = (
            OpenAIEmbedder(OpenAIEmbedderConfig(api_key=key))
            if key and not embed
            else None
        )
        self.embed = embed or (self._embed if self.provider else None)

    async def _embed(self, query: str) -> list[float]:
        assert self.provider
        return await self.provider.create(input_data=[query])

    async def close(self) -> None:
        if self.driver:
            await self.driver.close()
        if self.provider:
            await self.provider.client.close()

    def graph(self, owner: str, project: str) -> ProjectGraph:
        if self.driver is None:
            self.driver = graph_driver(self.url)
        return ProjectGraph(self.driver, owner, project)

    async def search(
        self,
        owner: str,
        query: str,
        project: str | None,
        kinds: list[str] | None,
        as_of: datetime | None,
    ) -> list[dict[str, Any]]:
        at = as_of.astimezone(UTC) if as_of else datetime.now(UTC)
        async with self.sessions() as session:
            projects = await db.indexed_projects(
                session, owner_id=owner, project=project
            )
        if not projects or kinds == []:
            return []
        safe = redact(query)[0]
        async with asyncio.TaskGroup() as tasks:
            vector = tasks.create_task(self.embed(safe)) if self.embed else None
            searches = [
                tasks.create_task(self._project(owner, slug, safe, vector, kinds, at))
                for slug in projects
            ]
        hits = [hit for task in searches for hit in task.result()]
        return sorted(hits, key=lambda hit: (-hit["relevance_score"], hit["fact_id"]))

    async def _project(
        self,
        owner: str,
        slug: str,
        query: str,
        vector: asyncio.Task[list[float]] | None,
        kinds: list[str] | None,
        at: datetime,
    ) -> list[dict[str, Any]]:
        async with self.capacity:
            lists = await self.graph(owner, slug).candidates(query, vector, at)
            edges = {e.uuid: e for ranking in lists for e in ranking}
            if not edges:
                return []
            scores = reciprocal_ranks([[e.uuid for e in ranking] for ranking in lists])
            async with self.sessions() as session:
                sources = await db.sources(
                    session,
                    owner_id=owner,
                    project=slug,
                    ids={i for e in edges.values() for i in e.episodes},
                    kinds=kinds,
                )
                cutoffs = await db.cutoffs(
                    session, owner_id=owner, facts=[f"{slug}/{key}" for key in edges]
                )
        hits = []
        for key, edge in edges.items():
            source = next((sources[i] for i in edge.episodes if i in sources), None)
            if source is None:
                continue
            ref = f"{slug}/{key}"
            start = edge.valid_at or source.created_at
            end = min(
                (v for v in (edge.invalid_at, cutoffs.get(ref)) if v), default=None
            )
            if visible(start, end, at):
                hits.append(
                    dict(
                        fact_id=ref,
                        fact=redact(edge.fact)[0],
                        project=slug,
                        memory_type=source.memory_type,
                        valid_from=timestamp(start),
                        invalid_at=timestamp(end) if end else None,
                        source_agent=source.source_agent,
                        episode_id=source.id,
                        relevance_score=round(scores[key], 7),
                    )
                )
        return hits

    async def invalidate(
        self, owner: str, client: str, ref: str, reason: str, at: datetime | None
    ) -> datetime | None:
        started = monotonic()
        slug, _, key = ref.partition("/")
        if str(UUID(key)) != key:
            raise ValueError("Expected a canonical fact reference")
        now = datetime.now(UTC)
        cutoff = at.astimezone(UTC) if at else now
        if cutoff > now:
            raise ValueError("Cannot invalidate in the future")
        async with self.sessions.begin() as session:
            if not await db.lock_owned_project(session, owner_id=owner, project=slug):
                return None
            graph = self.graph(owner, slug)
            edge = await graph.edge(key)
            if not edge or not await db.sources(
                session, owner_id=owner, project=slug, ids=set(edge.episodes)
            ):
                return None
            prior = await db.cutoffs(session, owner_id=owner, facts=[ref])
            if ref in prior:
                cutoff = prior[ref]
            else:
                if edge.invalid_at:
                    cutoff = min(cutoff, edge.invalid_at)
                session.add(
                    AuditEvent(
                        owner_id=owner,
                        actor_client_id=client,
                        tool_name="invalidate_fact",
                        resource_id=ref,
                        invalid_at=cutoff,
                        reason_redacted=redact(reason)[0],
                        latency_ms=int((monotonic() - started) * 1000),
                        status_code="invalidated",
                    )
                )
        await graph.expire(key, cutoff)
        return cutoff
