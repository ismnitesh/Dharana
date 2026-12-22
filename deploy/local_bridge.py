"""Translate newline-delimited MCP to Dharana's stateless JSON HTTP endpoint."""

import json
import sys
import time
from typing import Any

import httpx

GATEWAY = "http://127.0.0.1:8000"
TOKEN = "https://keycloak:8443/realms/dharana/protocol/openid-connect/token"


def forward(client: httpx.Client, line: bytes, secret: str) -> dict[str, Any] | None:
    # agy probes discovery before falling back to the SDK's initialize flow.
    message = json.loads(line)
    if isinstance(message, dict) and message.get("method") == "server/discover":
        if "id" not in message:
            return None
        return {
            "jsonrpc": "2.0",
            "id": message["id"],
            "error": {"code": -32601, "message": "Method not found"},
        }
    token = client.post(
        TOKEN,
        data={
            "client_id": "local-smoke",
            "client_secret": secret,
            "resource": "https://dharana.niteshagrawal.net/mcp",
            "grant_type": "client_credentials",
            "scope": "dharana:read dharana:write",
        },
    )
    token.raise_for_status()
    response = client.post(
        GATEWAY + "/mcp",
        content=line,
        headers={
            "Authorization": "Bearer " + token.json()["access_token"],
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    response.raise_for_status()
    if response.status_code == 202:
        return None
    result: dict[str, Any] = response.json()
    return result


def main() -> None:
    secret = sys.stdin.buffer.readline().decode().strip()
    with httpx.Client(timeout=10) as client:
        for _ in range(90):
            try:
                if (
                    client.get(GATEWAY + "/readyz").is_success
                    and client.get(
                        TOKEN.split("/protocol/")[0]
                        + "/.well-known/openid-configuration"
                    ).is_success
                ):
                    break
            except httpx.TransportError:
                pass
            time.sleep(1)
        else:
            sys.exit("Check local gateway and Keycloak readiness.")
        for line in sys.stdin.buffer:
            try:
                reply = forward(client, line, secret)
            except (httpx.HTTPError, ValueError, KeyError):
                sys.exit(
                    "Local MCP request failed. Check the stack and restart the client."
                )
            if reply is not None:
                print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
