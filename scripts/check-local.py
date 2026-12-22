"""Two independent SDK sessions, using exactly the manual CLI launch command."""

import asyncio
import sys
from contextlib import AsyncExitStack
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def connect(stack: AsyncExitStack) -> ClientSession:
    launch = StdioServerParameters(
        command="sh",
        args=[str(Path(__file__).with_name("local.sh").resolve()), "bridge"],
    )
    streams = await stack.enter_async_context(stdio_client(launch))
    session = await stack.enter_async_context(ClientSession(*streams))
    await session.initialize()
    tools = await session.list_tools()
    assert {t.name for t in tools.tools} == {
        "record_memory",
        "get_episode",
        "get_project_timeline",
        "search_memory",
        "invalidate_fact",
    }
    return session


async def call(session: ClientSession, name: str, **args: Any) -> dict[str, Any]:
    result = await session.call_tool(name, args)
    if result.isError or result.structuredContent is None:
        raise RuntimeError(f"{name} failed")
    return result.structuredContent


async def main() -> None:
    project = "trial-" + uuid4().hex[:12]
    async with AsyncExitStack() as stack:
        first = await connect(stack)
        if len(sys.argv) == 2:
            previous = sys.argv[1]
            rows = (await call(first, "get_project_timeline", project=previous))[
                "episodes"
            ]
            assert len(rows) == 2 and all(r["status"] == "indexed" for r in rows)
            hits = await call(
                first,
                "search_memory",
                project=previous,
                query="orchard",
                as_of=rows[-1]["created_at"],
            )
            assert hits["results"][0]["episode_id"] == rows[-1]["episode_id"]
            print(f"PASS {previous} retained timeline and history")
            return
        second = await connect(stack)
        for writer, reader, term in [
            (first, second, "orchard"),
            (second, first, "harbor"),
        ]:
            receipt = await call(
                writer,
                "record_memory",
                project=project,
                title="Trial",
                content=f"{term} uses PostgreSQL. PASSWORD=fixture-value",
                memory_type="decision",
                source_agent="offline-probe",
            )
            assert receipt["redactions_applied"] > 0
            key = receipt["episode_id"]
            timeline = await call(reader, "get_project_timeline", project=project)
            assert timeline["episodes"][0]["episode_id"] == key
            for _ in range(30):
                row = await call(reader, "get_episode", episode_id=key)
                if row["status"] in ("indexed", "failed"):
                    break
                await asyncio.sleep(0.5)
            assert row["status"] == "indexed", row["status"]
            assert term in row["content"] and "fixture-value" not in row["content"]
            query = dict(project=project, query=term)
            hits = await call(reader, "search_memory", **query)
            fact = hits["results"][0]
            assert fact["episode_id"] == key and "fixture-value" not in fact["fact"]
            before = datetime.now(UTC).isoformat()
            await call(
                reader, "invalidate_fact", fact_id=fact["fact_id"], reason="End trial"
            )
            assert not (await call(writer, "search_memory", **query))["results"]
            history = await call(writer, "search_memory", **query, as_of=before)
            assert history["results"][0]["episode_id"] == key
    print(f"PASS {project} both directions, five tools, DLP and historical retrieval")


if __name__ == "__main__":
    asyncio.run(main())
