import json

import pytest
from httpx import AsyncClient

from tests.conftest import Identity, rpc


@pytest.mark.anyio
async def test_metrics_and_safe_events(
    client: AsyncClient,
    identity: Identity,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert (await client.get("/metrics")).status_code == 404
    await client.post("/mcp?private=never-log-me")
    await rpc(
        client,
        identity.headers(sub="never-log-me"),
        "tools/call",
        name="search_memory",
        arguments={"query": "never-log-me", "limit": 0},
    )
    await rpc(
        client, identity.headers(), "tools/call", name="never-log-me", arguments={}
    )
    metrics = await client.get("/metrics", headers={"host": "127.0.0.1:8000"})
    assert metrics.status_code == 200
    assert metrics.headers["content-type"].startswith("text/plain")
    assert 'dharana_http_requests_total{route="mcp",status="401"} 1.0' in metrics.text
    assert (
        'dharana_tool_seconds_count{outcome="error",tool="search_memory"} 1.0'
        in metrics.text
    )
    output = capsys.readouterr().out
    assert "never-log-me" not in output + metrics.text + caplog.text
    events = [json.loads(line) for line in output.splitlines()]
    assert any(event.get("tool") == "search_memory" for event in events)
    assert all(
        set(event) <= {"event", "tool", "outcome", "duration_ms", "status", "route"}
        for event in events
    )
