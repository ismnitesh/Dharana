"""Fixed resource identifier, independent of request headers."""

from starlette.responses import JSONResponse

ORIGIN = "https://dharana.niteshagrawal.net"
RESOURCE = ORIGIN + "/mcp"
METADATA = "/.well-known/oauth-protected-resource"
READ = "dharana:read"
WRITE = "dharana:write"


def metadata(issuer: str) -> JSONResponse:
    return JSONResponse(
        {
            "resource": RESOURCE,
            "authorization_servers": [issuer],
            "scopes_supported": [READ, WRITE],
            "bearer_methods_supported": ["header"],
        }
    )


def challenge(scope: str | None = None) -> JSONResponse:
    error = "insufficient_scope" if scope else "invalid_token"
    header = f'Bearer resource_metadata="{ORIGIN}{METADATA}", error="{error}"'
    if scope:
        header += f', scope="{scope}"'
    return JSONResponse(
        {"error": error},
        status_code=403 if scope else 401,
        headers={"WWW-Authenticate": header, "Cache-Control": "no-store"},
    )
