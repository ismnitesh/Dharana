"""Caller supplies a transaction and identity from the verified principal."""

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from time import monotonic
from typing import Literal
from uuid import uuid4

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from dharana.db.models import AuditEvent, Episode, Project
from dharana.dlp.redactor import redact


@dataclass(frozen=True)
class Receipt:
    episode_id: str
    status: Literal["queued", "duplicate"]
    redactions_applied: int


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _validate_project(owner_id: str, project: str) -> None:
    if not owner_id or not re.fullmatch("[a-z0-9][a-z0-9-]{0,62}", project):
        raise ValueError("Invalid owner or project")
    if redact(project)[1]:
        raise ValueError("Choose a project slug without credentials")


async def record_memory(
    session: AsyncSession,
    *,
    owner_id: str,
    project: str,
    title: str,
    content: str,
    memory_type: str,
    source_agent: str = "unknown",
    tags: tuple[str, ...] | list[str] = (),
    idempotency_key: str | None = None,
    actor_client_id: str = "unknown",
) -> Receipt:
    """Persist within the caller's transaction. Return to clients only after commit."""
    start = monotonic()
    _validate_project(owner_id, project)
    if memory_type not in {
        "decision",
        "bug_fix",
        "architecture",
        "handoff",
        "command",
        "preference",
    }:
        raise ValueError("Invalid memory type")
    if (
        not 1 <= len(title) <= 140
        or not 1 <= len(content) <= 12000
        or len(tags) > 10
        or len(idempotency_key or "") > 128
    ):
        raise ValueError("Invalid memory field length")

    fields = [redact(value) for value in (content, title, source_agent, *tags)]
    body, heading, agent, *labels = [value for value, _ in fields]
    count = sum(n for _, n in fields)
    digest = _digest(body)
    key = _digest(idempotency_key) if idempotency_key is not None else None

    await session.execute(
        insert(Project)
        .values(id=uuid4(), owner_id=owner_id, slug=project)
        .on_conflict_do_nothing(index_elements=["owner_id", "slug"])
    )
    project_id = (
        await session.scalars(
            select(Project.id).where(
                Project.owner_id == owner_id, Project.slug == project
            )
        )
    ).one()

    statement = (
        insert(Episode)
        .values(
            id=str(uuid4()),
            owner_id=owner_id,
            project_id=project_id,
            title=heading,
            raw_content_redacted=body,
            content_sha256=digest,
            memory_type=memory_type,
            source_agent=agent,
            tags=labels,
            idempotency_key=key,
            redactions_applied=count,
        )
        .on_conflict_do_nothing()
        .returning(Episode.id)
    )
    episode_id = await session.scalar(statement)
    if episode_id is None:
        # READ COMMITTED sees the winning transaction on the next statement.
        match = Episode.content_sha256 == digest
        query = select(Episode.id).where(
            Episode.owner_id == owner_id, Episode.project_id == project_id
        )
        if key is not None:
            same_key = Episode.idempotency_key == key
            match = or_(match, same_key)
            query = query.order_by(same_key.desc().nulls_last())
        existing = (await session.scalars(query.where(match).limit(1))).one()
        receipt = Receipt(existing, "duplicate", count)
    else:
        receipt = Receipt(episode_id, "queued", count)
    session.add(
        AuditEvent(
            owner_id=owner_id,
            actor_client_id=actor_client_id,
            tool_name="record_memory",
            resource_id=receipt.episode_id,
            latency_ms=int((monotonic() - start) * 1000),
            status_code=receipt.status,
        )
    )
    return receipt


async def get_episode(
    session: AsyncSession, *, owner_id: str, episode_id: str
) -> Episode | None:
    return await session.scalar(
        select(Episode).where(Episode.owner_id == owner_id, Episode.id == episode_id)
    )


async def list_episodes(
    session: AsyncSession,
    *,
    owner_id: str,
    project: str,
    memory_types: list[str] | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = 15,
) -> list[Episode]:
    _validate_project(owner_id, project)
    if not 1 <= limit <= 30:
        raise ValueError("Invalid timeline limit")
    query = (
        select(Episode)
        .join(Project)
        .where(
            Project.owner_id == owner_id,
            Episode.owner_id == owner_id,
            Project.slug == project,
        )
    )
    if memory_types is not None:
        query = query.where(Episode.memory_type.in_(memory_types))
    if since is not None:
        query = query.where(Episode.created_at >= since)
    if until is not None:
        query = query.where(Episode.created_at <= until)
    return list(
        await session.scalars(
            query.order_by(Episode.created_at.desc(), Episode.id.desc()).limit(limit)
        )
    )


async def project_slug(
    session: AsyncSession, *, owner_id: str, episode: Episode
) -> str:
    return (
        await session.scalars(
            select(Project.slug).where(
                Project.owner_id == owner_id, Project.id == episode.project_id
            )
        )
    ).one()


async def claim_episode(
    session: AsyncSession, *, owner_id: str, episode_id: str
) -> None:
    """Mark queued episodes processing before extraction."""
    await session.execute(
        update(Episode)
        .where(
            Episode.owner_id == owner_id,
            Episode.id == episode_id,
            Episode.status == "queued",
        )
        .values(status="processing")
    )


async def lock_project(
    session: AsyncSession, *, owner_id: str, episode_id: str
) -> str | None:
    """Serialize graph changes per project while allowing FK checks on new writes."""
    return await session.scalar(
        select(Project.slug)
        .join(Episode)
        .where(
            Project.owner_id == owner_id,
            Episode.owner_id == owner_id,
            Episode.id == episode_id,
        )
        .with_for_update(of=Project, key_share=True)
    )


async def finish_episode(
    session: AsyncSession, *, owner_id: str, episode_id: str, failed: bool
) -> None:
    await session.execute(
        update(Episode)
        .where(
            Episode.owner_id == owner_id,
            Episode.id == episode_id,
            Episode.status == "processing",
        )
        .values(
            status="failed" if failed else "indexed",
            processed_at=func.clock_timestamp(),
            error_message="extraction_failed" if failed else None,
        )
    )


async def indexed_projects(
    session: AsyncSession, *, owner_id: str, project: str | None
) -> list[str]:
    stmt = (
        select(Project.slug)
        .join(Episode)
        .where(
            Project.owner_id == owner_id,
            Episode.owner_id == owner_id,
            Episode.status == "indexed",
        )
        .distinct()
    )
    if project is not None:
        _validate_project(owner_id, project)
        stmt = stmt.where(Project.slug == project)
    return list(await session.scalars(stmt))


async def sources(
    session: AsyncSession,
    *,
    owner_id: str,
    project: str,
    ids: set[str],
    kinds: list[str] | None = None,
) -> dict[str, Episode]:
    stmt = (
        select(Episode)
        .join(Project)
        .where(
            Episode.owner_id == owner_id,
            Project.owner_id == owner_id,
            Project.slug == project,
            Episode.id.in_(ids),
            Episode.status == "indexed",
        )
    )
    if kinds is not None:
        stmt = stmt.where(Episode.memory_type.in_(kinds))
    return {row.id: row for row in await session.scalars(stmt)}


async def cutoffs(
    session: AsyncSession, *, owner_id: str, facts: list[str]
) -> dict[str, datetime]:
    rows = await session.execute(
        select(AuditEvent.resource_id, AuditEvent.invalid_at).where(
            AuditEvent.owner_id == owner_id,
            AuditEvent.tool_name == "invalidate_fact",
            AuditEvent.resource_id.in_(facts),
        )
    )
    return {key: end for key, end in rows if key and end}


async def lock_owned_project(
    session: AsyncSession, *, owner_id: str, project: str
) -> bool:
    _validate_project(owner_id, project)
    return (
        await session.scalar(
            select(Project.id)
            .where(Project.owner_id == owner_id, Project.slug == project)
            .with_for_update(key_share=True)
        )
        is not None
    )
