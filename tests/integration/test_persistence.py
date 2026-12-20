import asyncio
import hashlib
import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from dharana.db.models import AuditEvent
from dharana.db.repositories import get_episode, list_episodes, record_memory

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    url = os.getenv("DHARANA_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Set DHARANA_TEST_POSTGRES_URL to a migrated test database")
    db = create_async_engine(url)
    try:
        yield db
    finally:
        await db.dispose()


async def test_isolation_and_dlp(engine: AsyncEngine) -> None:
    sessions = async_sessionmaker(engine)
    owner = str(uuid4())
    secret = "ghp_" + "FAKE" * 9  # gitleaks:allow
    statements: list[str] = []
    event.listen(
        engine.sync_engine,
        "before_cursor_execute",
        lambda *args: statements.append(str(args[2:4])),
    )
    async with sessions.begin() as session:
        result = await record_memory(
            session,
            owner_id=owner,
            project="core",
            title=secret,
            content="password=" + secret,
            tags=[secret],
            source_agent=secret,
            memory_type="decision",
            idempotency_key=secret,
        )
        assert result.redactions_applied == 4
    assert statements and all(secret not in sql for sql in statements)
    async with sessions() as session:
        for tenant in (owner + "b", owner):
            row = await get_episode(
                session, owner_id=tenant, episode_id=result.episode_id
            )
            timeline = await list_episodes(session, owner_id=tenant, project="core")
            if tenant != owner:
                assert row is None and timeline == []
                continue
            assert row and timeline == [row]
            assert row.status == "queued"
            assert row.raw_content_redacted == "password=[REDACTED:CREDENTIAL]"
            assert (
                row.content_sha256
                == hashlib.sha256(row.raw_content_redacted.encode()).hexdigest()
            )
            assert row.tags == ["[REDACTED:GITHUB]"]
        audit = await session.scalar(
            select(AuditEvent).where(AuditEvent.owner_id == owner)
        )
        assert audit and audit.resource_id == result.episode_id


async def test_concurrent_dedup(engine: AsyncEngine) -> None:
    owner = str(uuid4())
    sessions = async_sessionmaker(engine)

    async def write(
        tenant: str, slug: str, text: str, key: str | None
    ) -> tuple[str, str]:
        async with sessions.begin() as session:
            result = await record_memory(
                session,
                owner_id=tenant,
                project=slug,
                title="Example",
                content=text,
                memory_type="handoff",
                idempotency_key=key,
            )
            return result.episode_id, result.status

    writes = await asyncio.gather(
        *(write(owner, "one", "token=fake", "retry") for _ in range(4))
    )
    first = writes[0][0]
    assert {w[0] for w in writes} == {first}
    assert sorted(w[1] for w in writes) == ["duplicate"] * 3 + ["queued"]
    assert await write(owner, "one", "changed", "retry") == (first, "duplicate")
    assert await write(owner, "one", "token=other", None) == (first, "duplicate")
    assert (await write(owner, "two", "token=fake", "retry"))[0] != first
    assert (await write(owner + "b", "one", "token=fake", "retry"))[0] != first


async def test_secret_families_never_reach_sql(engine: AsyncEngine) -> None:
    label = "PRIVATE KEY"
    samples = [
        'key="TOKEN=FAKE"',
        "AKIA" + "FAKE" * 4,
        "ASIA" + "FAKE" * 4,
        "github_pat_" + "FAKE" * 9,
        "sk-ant-" + "FAKE" * 8,
        "sk-" + "FAKE" * 8,
        "AIza" + "FAKE" * 9,
        "Bearer FAKE",
        "eyJFAKE.FAKE.FAKE",
        f"-----BEGIN {label}-----\nFAKE\n-----END {label}-----",
        "AWS_SECRET_ACCESS_KEY=FAKE",
        "signing_key=FAKE1234567890abcd",
    ]
    statements: list[str] = []
    event.listen(
        engine.sync_engine,
        "before_cursor_execute",
        lambda *args: statements.append(str(args[2:4])),
    )
    async with async_sessionmaker(engine).begin() as session:
        result = await record_memory(
            session,
            owner_id=str(uuid4()),
            project="core",
            title="Synthetic fixtures",
            content="\n".join(samples),
            memory_type="bug_fix",
        )
        assert result.redactions_applied == len(samples)
    assert statements and all("FAKE" not in sql for sql in statements)


async def test_secret_slug_rejected_before_queries(engine: AsyncEngine) -> None:
    statements: list[str] = []
    event.listen(
        engine.sync_engine,
        "before_cursor_execute",
        lambda *args: statements.append(str(args[2:4])),
    )
    slug = "sk-" + "x" * 24  # gitleaks:allow
    owner = str(uuid4())
    async with async_sessionmaker(engine).begin() as session:
        with pytest.raises(ValueError, match="project"):
            await record_memory(
                session,
                owner_id=owner,
                project=slug,
                title="test",
                content="test",
                memory_type="command",
            )
        with pytest.raises(ValueError, match="project"):
            await list_episodes(session, owner_id=owner, project=slug)
    assert not statements
