"""ASGI entry point for the authenticated Streamable HTTP resource."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from mcp.server.transport_security import (
    RequestBodyLimitMiddleware,
    TransportSecurityMiddleware,
    TransportSecuritySettings,
)
from mcp.types import (
    ClientNotification,
    ClientRequest,
    JSONRPCMessage,
    JSONRPCNotification,
    JSONRPCRequest,
)
from redis.asyncio import Redis
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from dharana.auth.metadata import METADATA, ORIGIN, READ, WRITE, challenge, metadata
from dharana.auth.verifier import Verifier
from dharana.config import GatewaySettings
from dharana.mcp.server import TOOLS, MemoryServer, failure, required_scope
from dharana.retrieval.service import Embed, Retrieval

BODY_LIMIT = 65536


def create_app(
    settings: GatewaySettings | None = None,
    *,
    embed_query: Embed | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Starlette:
    config = settings or GatewaySettings()
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["dharana.niteshagrawal.net", "127.0.0.1:*", "localhost:*"],
        allowed_origins=[ORIGIN],
    )
    guard = TransportSecurityMiddleware(security)
    http = httpx.AsyncClient(transport=transport, timeout=5, follow_redirects=False)
    verifier = Verifier(config, http)
    engine = create_async_engine(
        make_url(str(config.postgres_url)).set(drivername="postgresql+asyncpg"),
        hide_parameters=True,
    )
    redis = Redis.from_url(
        str(config.redis_url), socket_connect_timeout=2, socket_timeout=2
    )
    sessions = async_sessionmaker(engine)
    retrieval = Retrieval(
        sessions,
        str(config.falkordb_url),
        config.search_api_key.get_secret_value() if config.search_api_key else None,
        embed_query,
    )
    server = MemoryServer(sessions, redis, security, BODY_LIMIT, retrieval)
    app = server.streamable_http_app()

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        try:
            async with server.session_manager.run():
                yield
        finally:
            await http.aclose()
            await redis.aclose()
            await engine.dispose()
            await retrieval.close()

    app.router.lifespan_context = lifespan

    async def gateway(request: Request, call_next: RequestResponseEndpoint) -> Response:
        headers = request.headers
        if any(
            len(headers.getlist(k)) > 1 for k in ("host", "origin", "authorization")
        ):
            return Response(status_code=400)
        _, sep, port = headers.get("host", "").partition(":")
        if sep and (
            not port.isascii()
            or not port.isdigit()
            or len(port) > 5
            or not 1 <= int(port) <= 65535
        ):
            return Response(status_code=421)
        rejected = await guard.validate_request(request)
        if rejected is not None:
            return rejected
        path = request.scope["path"]
        if request.method == "GET":
            if path in (METADATA, METADATA + "/mcp"):
                return metadata(config.issuer)
            if (
                path == "/metrics"
                and request.client
                and request.client.host in {"127.0.0.1", "::1"}
                and headers["host"].split(":")[0] in {"127.0.0.1", "localhost"}
            ):
                return server.telemetry.scrape()
            if path == "/healthz":
                return JSONResponse({"status": "ok"})
            if path == "/readyz":
                try:
                    async with engine.connect() as connection:
                        await connection.execute(text("SELECT 1"))
                    await redis.ping()
                except Exception:
                    return JSONResponse({"status": "unavailable"}, status_code=503)
                return JSONResponse({"status": "ready"})
        if path != "/mcp":
            return Response(status_code=404)
        principal = await verifier.verify(headers.get("authorization", ""))
        if principal is None:
            return challenge()
        if not principal.scopes.intersection({READ, WRITE}):
            return challenge(READ + " " + WRITE)
        if request.method == "POST":
            try:
                message = JSONRPCMessage.model_validate_json(await request.body()).root
                # Reject malformed envelopes before SDK validation can log input.
                if isinstance(message, JSONRPCRequest):
                    if message.method == "tools/call":
                        params = message.params or {}
                        name = params.get("name")
                        if not isinstance(name, str):
                            return Response(status_code=400)
                        scope = required_scope(name)
                        if scope not in principal.scopes:
                            return challenge(scope)
                        if name not in TOOLS:
                            error = failure(
                                "NOT_FOUND", "Unknown tool.", "Refresh tools/list."
                            )
                        elif not isinstance(params.get("arguments", {}), dict):
                            error = failure(
                                "INVALID_ARGUMENT",
                                "Expected an object.",
                                "Check the schema in tools/list.",
                            )
                        else:
                            error = None
                        if error is not None:
                            return JSONResponse(
                                {
                                    "jsonrpc": "2.0",
                                    "id": message.id,
                                    "result": error.model_dump(
                                        by_alias=True, exclude_none=True
                                    ),
                                }
                            )
                    ClientRequest.model_validate(message.model_dump())
                elif isinstance(message, JSONRPCNotification):
                    ClientNotification.model_validate(message.model_dump())
            except (ValueError, RecursionError):
                return JSONResponse({"error": "Invalid MCP request"}, status_code=400)
        request.state.principal = principal
        return await call_next(request)

    async def observed(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        status = 500
        try:
            response = await gateway(request, call_next)
            status = response.status_code
            return response
        finally:
            server.telemetry.http(request.scope["path"], status)

    app.add_middleware(BaseHTTPMiddleware, dispatch=observed)
    app.add_middleware(RequestBodyLimitMiddleware, max_body_size=BODY_LIMIT)
    return app
