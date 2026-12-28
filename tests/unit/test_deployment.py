import json
from pathlib import Path

import pytest

from deploy.smoke import seed
from dharana.auth.metadata import READ, RESOURCE, WRITE

DEPLOY = Path("deploy")


def test_realm() -> None:
    realm = json.loads((DEPLOY / "realm.json").read_text())
    clients = {c["clientId"]: c for c in realm["clients"]}
    assert clients["dharana"]["attributes"]["resource_url"] == RESOURCE
    cli = clients["dharana-local"]
    assert cli["attributes"]["pkce.code.challenge.method"] == "S256"
    assert not cli["directAccessGrantsEnabled"] and cli["publicClient"]
    assert {READ, WRITE} <= set(cli["optionalClientScopes"])
    assert realm["clientPolicies"]["policies"][0]["enabled"]


def test_assets() -> None:
    docker = Path("Dockerfile").read_text()
    assert docker.count("FROM ") >= 2 and "USER 10001" in docker
    proxy = (DEPLOY / "nginx.conf").read_text()
    assert "ssl_protocols TLSv1.3;" in proxy
    assert "proxy_buffering off;" in proxy and "client_max_body_size 64k;" in proxy
    assert "location = /metrics" not in proxy
    dashboard = json.loads((DEPLOY / "dashboard.json").read_text())
    queries = [t["expr"] for p in dashboard["panels"] for t in p["targets"]]
    assert any("dharana_tool_seconds_bucket" in q for q in queries)


def test_seed_uses_runtime_placeholder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "realm.json"
    monkeypatch.setenv("REALM_FILE", str(target))
    monkeypatch.setenv("SMOKE_SECRET", "fixture-only")
    seed()
    assert "fixture-only" not in target.read_text()
    realm = json.loads(target.read_text())
    client = next(c for c in realm["clients"] if c["clientId"] == "local-smoke")
    assert client["secret"] == "${SMOKE_SECRET}"
    assert client["serviceAccountsEnabled"]
    assert client["protocolMappers"] == realm["clients"][1]["protocolMappers"]
