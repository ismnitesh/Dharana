"""Read and project facts inside one server-selected FalkorDB graph."""

import asyncio
import re
from collections import Counter
from datetime import datetime
from math import log1p

from graphiti_core.driver.falkordb_driver import FalkorDriver
from graphiti_core.edges import EntityEdge
from graphiti_core.errors import EdgeNotFoundError
from graphiti_core.search.search_filters import (
    ComparisonOperator,
    DateFilter,
    SearchFilters,
)
from graphiti_core.search.search_utils import (
    edge_bfs_search,
    edge_fulltext_search,
    edge_similarity_search,
    node_fulltext_search,
)

from dharana.graph.engine import GroupDriver, group_id

POOL = 60


def bm25(query: str, documents: list[str]) -> list[int]:
    """Rerank the full-text pool with Okapi BM25 (k1=1.2, b=0.75)."""
    counts = [Counter(re.findall(r"\w+", doc.casefold())) for doc in documents]
    n = len(counts)
    average = sum(c.total() for c in counts) / n if n else 0
    if not average:
        return list(range(n))
    scores = [0.0] * n
    for term in set(query.casefold().split()):
        df = sum(term in doc for doc in counts)
        weight = log1p((n - df + 0.5) / (df + 0.5))
        for i, doc in enumerate(counts):
            freq = doc[term]
            scores[i] += (
                weight
                * freq
                * 2.2
                / (freq + 1.2 * (0.25 + 0.75 * doc.total() / average))
            )
    return sorted(range(n), key=lambda i: -scores[i])


class ProjectGraph:
    def __init__(self, driver: GroupDriver, owner: str, project: str):
        self.root = driver
        self.group = group_id(owner, project)

    async def scoped(self) -> FalkorDriver:
        await self.root.prepare(self.group)
        return self.root.clone(self.group)

    async def candidates(
        self, query: str, vector: asyncio.Task[list[float]] | None, at: datetime
    ) -> list[list[EntityEdge]]:
        driver = await self.scoped()
        groups = [self.group]
        null = DateFilter(comparison_operator=ComparisonOperator.is_null)
        filters = SearchFilters(
            valid_at=[
                [null],
                [
                    DateFilter(
                        date=at, comparison_operator=ComparisonOperator.less_than_equal
                    )
                ],
            ],
            invalid_at=[
                [null],
                [
                    DateFilter(
                        date=at, comparison_operator=ComparisonOperator.greater_than
                    )
                ],
            ],
        )
        terms = " ".join(re.findall(r"\w+", query)[:32])

        async def traverse() -> list[EntityEdge]:
            nodes = await node_fulltext_search(
                driver, terms, SearchFilters(), groups, limit=8
            )
            return await edge_bfs_search(
                driver,
                [n.uuid for n in nodes if n.group_id == self.group],
                2,
                filters,
                groups,
                limit=POOL,
            )

        async def semantic() -> list[EntityEdge]:
            if vector is None:
                return []
            return await edge_similarity_search(
                driver, await vector, filters, groups, limit=POOL
            )

        async with asyncio.TaskGroup() as tasks:
            keyword = tasks.create_task(
                edge_fulltext_search(driver, terms, filters, groups, limit=POOL)
            )
            neighbors = tasks.create_task(traverse())
            similar = tasks.create_task(semantic())
        pools = [
            [e for e in task.result() if e.group_id == self.group]
            for task in (keyword, neighbors, similar)
        ]

        order = bm25(terms, [e.fact for e in pools[0]])
        pools[0] = [pools[0][i] for i in order]
        return pools

    async def edge(self, edge_id: str) -> EntityEdge | None:
        driver = await self.scoped()
        try:
            edge = await driver.entity_edge_ops.get_by_uuid(driver, edge_id, self.group)
        except EdgeNotFoundError:
            return None
        return edge if edge.group_id == self.group else None

    async def expire(self, edge_id: str, at: datetime) -> None:
        driver = await self.scoped()
        rows, _, _ = await driver.execute_query(
            "MATCH ()-[e:RELATES_TO {uuid:$uuid,group_id:$group}]->() "
            "SET e.invalid_at=CASE WHEN e.invalid_at IS NULL OR e.invalid_at > $cutoff "
            "THEN $cutoff ELSE e.invalid_at END RETURN e.uuid AS id",
            uuid=edge_id,
            group=self.group,
            cutoff=at.isoformat(),
        )
        if not rows:
            raise RuntimeError("Projection unavailable")
