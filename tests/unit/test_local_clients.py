import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import httpx
import pytest

from deploy.local_bridge import forward
from deploy.local_worker import OfflineIndex
from dharana.graph.engine import group_id


def test_forward_uses_internal_gateway_and_suppresses_notifications() -> None:
    seen = []

    def serve(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        if request.url.host == "keycloak":
            assert b"client_credentials" in request.content
            assert b"dharana%3Awrite" in request.content
            return httpx.Response(200, json={"access_token": "fixture"})
        assert request.headers["authorization"] == "Bearer fixture"
        assert request.url.path == "/mcp"
        if "id" not in json.loads(request.content):
            return httpx.Response(202)
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 0, "result": {}})

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        assert (
            forward(client, b'{"method":"notifications/initialized"}', "fake") is None
        )
        assert forward(client, b'{"id":0,"method":"tools/list"}', "fake") == {
            "jsonrpc": "2.0",
            "id": 0,
            "result": {},
        }
    assert seen == ["keycloak", "127.0.0.1"] * 2


@pytest.mark.asyncio
async def test_offline_scoped_redacted_retry() -> None:
    driver = MagicMock()
    driver.prepare = AsyncMock()
    scoped = driver.clone.return_value
    save = scoped.entity_edge_ops.save = AsyncMock()
    scoped.entity_node_ops.save = AsyncMock()
    index = OfflineIndex(driver)
    episode = str(uuid4())
    now = datetime.now(UTC)
    for _ in range(2):
        await index.index(
            owner_id="alice",
            project="demo",
            episode_id=episode,
            title="Decision",
            content="PASSWORD=fixture-value",
            created_at=now,
        )
    driver.clone.assert_called_with(group_id("alice", "demo"))
    first, second = [call.args[1] for call in save.await_args_list]
    assert first.uuid == second.uuid
    assert first.episodes == [episode] and first.valid_at == now
    assert "fixture-value" not in first.fact
    assert first.group_id == group_id("alice", "demo")


def test_failed_seed_can_resume_without_rotating_credentials(tmp_path: Path) -> None:
    docker = tmp_path / "docker"
    docker.write_text("#!/bin/sh\necho unix:///fixture\n")
    uv = tmp_path / "uv"
    uv.write_text(
        '#!/bin/sh\ntest -f "$HOME/resume" || exit 1\necho "{}" > "$REALM_FILE"\n'
    )
    openssl = tmp_path / "openssl"
    openssl.write_text("#!/bin/sh\necho fixture\n")
    for script in (docker, uv, openssl):
        script.chmod(0o700)
    env = dict(os.environ, HOME=str(tmp_path), PATH=f"{tmp_path}:/usr/bin:/bin")

    def start() -> int:
        return subprocess.run(
            ["sh", "scripts/local.sh", "up"], env=env, timeout=5
        ).returncode

    assert start() != 0
    directory = tmp_path / ".local/share/dharana-local"
    original = (directory / "client").read_bytes()
    (tmp_path / "resume").touch()
    assert start() == 0
    assert (directory / "realm.json").exists()
    assert (directory / "client").read_bytes() == original
    # Existing installations must replace the old generated import on next up.
    realm = directory / "realm.json"
    realm.write_text('{"legacy": true}')
    assert start() == 0
    assert json.loads(realm.read_text()) == {}
    assert (directory / "client").read_bytes() == original


def test_unsupported_discovery_allows_legacy_initialization() -> None:
    requests: list[str] = []

    def serve(request: httpx.Request) -> httpx.Response:
        if request.url.host == "keycloak":
            return httpx.Response(200, json={"access_token": "fixture"})
        requests.append(json.loads(request.content)["method"])
        assert request.headers["authorization"] == "Bearer fixture"
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 2, "result": {}})

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        probe = {
            "jsonrpc": "2.0",
            "method": "server/discover",
            "params": {
                "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28"}
            },
        }
        response = forward(client, json.dumps(dict(probe, id=1)).encode(), "fake")
        assert response and response["id"] == 1 and response["error"]["code"] == -32601
        assert forward(client, json.dumps(probe).encode(), "fake") is None
        init = b'{"jsonrpc":"2.0","id":2,"method":"initialize",'
        init += b'"params":{"protocolVersion":"2025-11-25"}}'
        assert forward(client, init, "fake") == {
            "jsonrpc": "2.0",
            "id": 2,
            "result": {},
        }
    assert requests == ["initialize"]
