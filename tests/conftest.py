"""Ephemeral identity provider. No persisted keys or bearer credentials."""

import json
import os
from collections.abc import AsyncIterator
from time import time
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from dharana.app import create_app
from dharana.config import GatewaySettings
from dharana.graph.engine import graph_driver
from tests.retrieval_data import Corpus, embed

ISSUER = "https://issuer.example.test"
RESOURCE = "https://dharana.niteshagrawal.net/mcp"


class Identity:
    def __init__(self) -> None:
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.kid = "first"
        self.fetches = 0

    def jwks(self, request: httpx.Request) -> httpx.Response:
        assert str(request.url) == ISSUER + "/keys"
        self.fetches += 1
        key = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(self.key.public_key()))
        return httpx.Response(
            200, json={"keys": [dict(key, kid=self.kid, alg="ES256")]}
        )

    def headers(self, **changes: Any) -> dict[str, str]:
        claims = dict(
            iss=ISSUER,
            aud=RESOURCE,
            exp=int(time()) + 300,
            sub="alice",
            client_id="fixture",
            scope="dharana:read dharana:write",
        )
        token = jwt.encode(
            claims | changes, self.key, algorithm="ES256", headers={"kid": self.kid}
        )
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def identity() -> Identity:
    return Identity()


@pytest.fixture
async def client(
    identity: Identity, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> AsyncIterator[httpx.AsyncClient]:
    integration = request.node.get_closest_marker("storage")
    for name, default in (
        ("POSTGRES", "postgresql://localhost:1/unused"),
        ("REDIS", "redis://localhost:1"),
    ):
        value = os.getenv(f"DHARANA_TEST_{name}_URL") if integration else default
        if not value:
            pytest.skip("Requires migrated PostgreSQL and Redis test endpoints")
        monkeypatch.setenv(f"DHARANA_{name}_URL", value)
    monkeypatch.setenv(
        "DHARANA_FALKORDB_URL",
        os.getenv("DHARANA_TEST_FALKORDB_URL", "redis://localhost:1")
        if integration
        else "redis://localhost:1",
    )
    monkeypatch.setenv("DHARANA_ISSUER", ISSUER)
    monkeypatch.setenv("DHARANA_JWKS_URL", ISSUER + "/keys")
    app = create_app(
        GatewaySettings(),
        embed_query=embed,
        transport=httpx.MockTransport(identity.jwks),
    )
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="https://dharana.niteshagrawal.net",
            headers={"accept": "application/json, text/event-stream"},
        ) as c,
    ):
        yield c


async def rpc(
    client: httpx.AsyncClient, headers: dict[str, str], method: str, **params: Any
) -> httpx.Response:
    return await client.post(
        "/mcp",
        headers=headers,
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
    )


@pytest.fixture
def anyio_backend() -> str:
    # Keep the MCP lifespan and its AnyIO cancel scope in the same task.
    return "asyncio"


@pytest.fixture
async def corpus() -> AsyncIterator[Corpus]:
    url = os.getenv("DHARANA_TEST_POSTGRES_URL")
    graph = os.getenv("DHARANA_TEST_FALKORDB_URL")
    if not url or not graph:
        pytest.skip("Requires disposable PostgreSQL and FalkorDB")
    engine = create_async_engine(url, hide_parameters=True)
    driver = graph_driver(graph)
    try:
        yield Corpus(async_sessionmaker(engine), driver)
    finally:
        await driver.close()
        await engine.dispose()
