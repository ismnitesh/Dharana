"""Per-process metrics and JSON events with bounded, non-user labels."""

import json
from time import monotonic

from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest
from prometheus_client.exposition import CONTENT_TYPE_LATEST
from starlette.responses import Response


class Telemetry:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "dharana_http_requests",
            "Gateway requests",
            ["route", "status"],
            registry=self.registry,
        )
        self.tools = Histogram(
            "dharana_tool_seconds",
            "Authenticated tool duration",
            ["tool", "outcome"],
            buckets=(0.01, 0.05, 0.1, 0.15, 0.25, 0.3, 0.35, 0.4, 0.5, 1, 2, 5, 15, 60),
            registry=self.registry,
        )
        self.redactions = Counter(
            "dharana_redactions", "Redactions on new episodes", registry=self.registry
        )

    def http(self, path: str, status: int) -> None:
        route = path[1:] if path in {"/mcp", "/readyz", "/healthz"} else "other"
        self.requests.labels(route, str(status)).inc()
        print(json.dumps(dict(event="http", route=route, status=status)), flush=True)

    def tool(self, name: str, start: float, error: bool) -> None:
        duration = monotonic() - start
        outcome = "error" if error else "success"
        self.tools.labels(name, outcome).observe(duration)
        print(
            json.dumps(
                dict(
                    event="tool",
                    tool=name,
                    outcome=outcome,
                    duration_ms=round(duration * 1000, 2),
                )
            ),
            flush=True,
        )

    def scrape(self) -> Response:
        return Response(
            generate_latest(self.registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST, "Cache-Control": "no-store"},
        )
