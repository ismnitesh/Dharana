"""Run only through rehearse.sh inside the disposable Compose network."""

import json
import os
import secrets
import sys
import time
from pathlib import Path

import httpx

ORIGIN = "https://dharana.niteshagrawal.net"
RESOURCE = ORIGIN + "/mcp"
ISSUER = "https://keycloak:8443/realms/dharana"


def seed() -> None:
    realm = json.loads(Path("deploy/realm.json").read_text())
    manual = realm["clients"][1]
    realm["clients"].append(
        dict(
            clientId="local-smoke",
            protocol="openid-connect",
            publicClient=False,
            serviceAccountsEnabled=True,
            standardFlowEnabled=False,
            directAccessGrantsEnabled=False,
            secret="${SMOKE_SECRET}",
            optionalClientScopes=manual["optionalClientScopes"],
            protocolMappers=manual["protocolMappers"],
        )
    )
    Path(os.environ["REALM_FILE"]).write_text(json.dumps(realm))


def verify(client: httpx.Client) -> None:
    for _ in range(90):
        try:
            discovery = client.get(ISSUER + "/.well-known/openid-configuration")
            if discovery.is_success and client.get(ORIGIN + "/readyz").is_success:
                break
        except httpx.TransportError:
            pass
        time.sleep(2)
    else:
        raise RuntimeError("Local issuer or gateway did not become ready")
    assert discovery.json()["issuer"] == ISSUER
    assert discovery.json()["client_id_metadata_document_supported"]
    params = dict(
        client_id="dharana-local",
        response_type="code",
        redirect_uri="http://127.0.0.1:8765/callback",
        resource=RESOURCE,
        scope="openid dharana:read",
        state=secrets.token_urlsafe(24),
    )
    auth = ISSUER + "/protocol/openid-connect/auth"
    missing = client.get(auth, params=params)
    assert "kc-form-login" not in missing.text and missing.status_code in (
        302,
        303,
        400,
    )
    login = client.get(
        auth,
        params=dict(
            params,
            code_challenge_method="S256",
            code_challenge=secrets.token_urlsafe(32),
        ),
    )
    assert login.is_success and "kc-form-login" in login.text
    assert client.get(ORIGIN + "/metrics").status_code == 404
    assert client.get("http://127.0.0.1:8000/metrics").is_success
    metadata = client.get(ORIGIN + "/.well-known/oauth-protected-resource").json()
    assert (
        metadata["authorization_servers"] == [ISSUER]
        and metadata["resource"] == RESOURCE
    )
    assert client.post(RESOURCE).status_code == 401
    endpoint = ISSUER + "/protocol/openid-connect/token"
    data = dict(
        grant_type="client_credentials",
        client_id="local-smoke",
        client_secret=sys.stdin.readline().strip(),
        scope="dharana:read dharana:write",
    )
    assert (
        client.post(
            endpoint, data=dict(data, resource="https://invalid.example/mcp")
        ).status_code
        == 400
    )
    token = client.post(endpoint, data=dict(data, resource=RESOURCE))
    token.raise_for_status()
    headers = {
        "Authorization": "Bearer " + token.json()["access_token"],
        "Accept": "application/json, text/event-stream",
    }

    def call(tool: str, **args: object) -> dict[str, object]:
        response = client.post(
            RESOURCE,
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool, "arguments": args},
            },
        )
        response.raise_for_status()
        result = response.json()["result"]
        assert not result["isError"]
        content = result["structuredContent"]
        assert isinstance(content, dict)
        return content

    receipt = call(
        "record_memory",
        project="smoke",
        memory_type="decision",
        title="Probe",
        content="TLS rehearsal",
    )
    assert (
        call("get_episode", episode_id=receipt["episode_id"])["content"]
        == "TLS rehearsal"
    )
    print("PASS PKCE, CIMD, TLS, private metrics, audience and signed write/read")


if __name__ == "__main__":
    if sys.argv[1:] == ["seed"]:
        seed()
    else:
        with httpx.Client(timeout=5) as client:
            verify(client)
