from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from httpx import AsyncClient

from tests.conftest import ISSUER, RESOURCE, Identity, rpc


@pytest.mark.anyio
async def test_discovery(client: AsyncClient) -> None:
    path = "/.well-known/oauth-protected-resource"
    for suffix in ("", "/mcp"):
        data = (await client.get(path + suffix)).json()
        assert data["resource"] == RESOURCE
        assert data["authorization_servers"] == [ISSUER]
        assert set(data["scopes_supported"]) == {"dharana:read", "dharana:write"}
    assert (await client.get("/healthz")).status_code == 200
    assert (await client.get("/readyz")).status_code == 503
    for response in ((await client.get("/mcp")), (await rpc(client, {}, "tools/list"))):
        assert response.status_code == 401
        assert (
            f'resource_metadata="{RESOURCE[:-4]}{path}"'
            in response.headers["www-authenticate"]
        )


@pytest.mark.parametrize(
    "claims",
    [
        {"exp": 0},
        {"iss": "https://another.test"},
        {"aud": "unrelated"},
        {"sub": ""},
        {"nbf": 4102444800},
        {"exp": None},
        {"scope": ["dharana:read"]},
    ],
)
@pytest.mark.anyio
async def test_bad_claims(
    client: AsyncClient, identity: Identity, claims: dict[str, Any]
) -> None:
    assert (
        await rpc(client, identity.headers(**claims), "tools/list")
    ).status_code == 401


@pytest.mark.anyio
async def test_rotation(client: AsyncClient, identity: Identity) -> None:
    first = identity.headers()
    assert (await rpc(client, first, "tools/list")).status_code == 200
    assert (await rpc(client, Identity().headers(), "tools/list")).status_code == 401
    assert identity.fetches == 1
    identity.key = ec.generate_private_key(ec.SECP256R1())
    identity.kid = "second"
    assert (await rpc(client, identity.headers(), "tools/list")).status_code == 200
    assert identity.fetches == 2


@pytest.mark.anyio
async def test_scopes(client: AsyncClient, identity: Identity) -> None:
    for tool, scope in [
        ("record_memory", "dharana:read"),
        ("invalidate_fact", "dharana:read"),
        ("search_memory", "dharana:write"),
        ("get_episode", "dharana:write"),
        ("get_project_timeline", "dharana:admin"),
    ]:
        response = await rpc(
            client, identity.headers(scope=scope), "tools/call", name=tool, arguments={}
        )
        assert response.status_code == 403
        assert "insufficient_scope" in response.headers["www-authenticate"]


@pytest.mark.anyio
async def test_transport(client: AsyncClient, identity: Identity) -> None:
    for field, value, status in [
        ("host", "bad.example", 421),
        ("origin", "https://bad.example", 403),
    ]:
        assert (
            await rpc(client, identity.headers() | {field: value}, "tools/list")
        ).status_code == status
    assert (
        await client.post("/mcp", headers=identity.headers(), content="x" * 65537)
    ).status_code == 413


@pytest.mark.anyio
async def test_tools(client: AsyncClient, identity: Identity) -> None:
    response = await rpc(client, identity.headers(), "tools/list")
    tools = response.json()["result"]["tools"]
    assert {t["name"] for t in tools} == {
        "record_memory",
        "get_episode",
        "get_project_timeline",
        "search_memory",
        "invalidate_fact",
    }
    for tool in tools:
        annotations = tool["annotations"]
        write = tool["name"] in {"record_memory", "invalidate_fact"}
        assert annotations["readOnlyHint"] is not write
        assert annotations["destructiveHint"] is write
        assert not annotations["openWorldHint"]
        assert tool["inputSchema"]["additionalProperties"] is False


@pytest.mark.parametrize(
    "args",
    [
        {"project": "valid", "owner_id": "bob"},
        {"project": "valid", "group_id": "bob"},
        {"project": "INVALID"},
        {"project": "core", "limit": 31},
        {"project": "core", "since": "yesterday"},
    ],
)
@pytest.mark.anyio
async def test_errors(
    client: AsyncClient, identity: Identity, args: dict[str, Any]
) -> None:
    response = await rpc(
        client,
        identity.headers(),
        "tools/call",
        name="get_project_timeline",
        arguments=args,
    )
    result = response.json()["result"]
    assert result["isError"]
    error = result["structuredContent"]
    assert error["error_code"] == "INVALID_ARGUMENT" and error["recovery_hint"]
    assert "Traceback" not in response.text


@pytest.mark.anyio
async def test_invalid_arguments_shape(client: AsyncClient, identity: Identity) -> None:
    response = await rpc(
        client,
        identity.headers(),
        "tools/call",
        name="record_memory",
        arguments=["fake-sensitive"],
    )
    assert "fake-sensitive" not in response.text
    assert (
        response.json()["result"]["structuredContent"]["error_code"]
        == "INVALID_ARGUMENT"
    )


@pytest.mark.anyio
async def test_scope_delimiter(client: AsyncClient, identity: Identity) -> None:
    headers = identity.headers(scope="unrelated\tdharana:write")
    assert (
        await rpc(client, headers, "tools/call", name="record_memory", arguments={})
    ).status_code in (401, 403)


@pytest.mark.anyio
async def test_oversized_host(client: AsyncClient, identity: Identity) -> None:
    headers = identity.headers() | {"host": "localhost:not-a-port"}
    assert (await rpc(client, headers, "tools/list")).status_code == 421


@pytest.mark.anyio
async def test_rsa_and_expired_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    import json
    from time import time

    import httpx
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa

    from dharana.auth import verifier
    from dharana.config import GatewaySettings

    for name, value in {
        "ISSUER": ISSUER,
        "JWKS_URL": ISSUER + "/keys",
        "POSTGRES_URL": "postgresql://localhost/db",
        "REDIS_URL": "redis://localhost",
        "FALKORDB_URL": "redis://localhost",
    }.items():
        monkeypatch.setenv("DHARANA_" + name, value)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    token = jwt.encode(
        dict(
            sub="owner",
            iss=ISSUER,
            exp=int(time()) + 300,
            aud=RESOURCE,
            scope="dharana:read",
        ),
        key,
        algorithm="RS256",
        headers={"kid": "rsa"},
    )
    now = 0
    monkeypatch.setattr(verifier, "monotonic", lambda: now)

    def keys(request: httpx.Request) -> httpx.Response:
        if now >= 600:
            return httpx.Response(503)
        return httpx.Response(200, json={"keys": [dict(jwk, kid="rsa", alg="RS256")]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(keys)) as client:
        check = verifier.Verifier(GatewaySettings(), client)
        who = await check.verify(f"Bearer {token}")
        assert who and who.owner_id == "owner"
        now = 601
        assert await check.verify(f"Bearer {token}") is None


def test_invalid_issuer_and_jwks(monkeypatch: pytest.MonkeyPatch) -> None:
    from pydantic import ValidationError

    from dharana.config import GatewaySettings

    monkeypatch.setenv("DHARANA_ISSUER", "http://unsafe.example")
    monkeypatch.setenv("DHARANA_JWKS_URL", "https://user@unsafe.example/keys")
    with pytest.raises(ValidationError) as exc:
        GatewaySettings()
    assert {e["loc"][0] for e in exc.value.errors()} >= {"issuer", "jwks_url"}


@pytest.mark.anyio
@pytest.mark.parametrize(
    "name,arguments",
    [
        ("search_memory", {"query": "   "}),
        ("search_memory", {"query": "test", "owner_id": "other"}),
        ("search_memory", {"query": "test", "group_id": "other"}),
        ("search_memory", {"query": "test", "limit": 16}),
        ("search_memory", {"query": "test", "as_of": "yesterday"}),
        ("invalidate_fact", {"fact_id": "test", "reason": " "}),
        ("invalidate_fact", {"fact_id": "test", "reason": "x" * 501}),
    ],
)
async def test_retrieval_validation(
    client: AsyncClient, identity: Identity, name: str, arguments: dict[str, Any]
) -> None:
    response = await rpc(
        client, identity.headers(), "tools/call", name=name, arguments=arguments
    )
    result = response.json()["result"]
    assert (
        result["isError"]
        and result["structuredContent"]["error_code"] == "INVALID_ARGUMENT"
    )
