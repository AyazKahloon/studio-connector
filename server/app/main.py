"""FastAPI app: HTTP endpoints plus the MCP server mounted at /mcp."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db.session import make_engine
from app.logging import configure_logging
from app.mcp.server import build_mcp

log = structlog.get_logger()


def _transport_security(settings: Settings) -> TransportSecuritySettings:
    # DNS-rebinding protection: only accept our own Host headers. Hosts call
    # /mcp server-to-server, so the public tunnel/Cloud Run host must be listed.
    # "host:*" only matches when a port is present, so list the bare forms too.
    hosts = ["127.0.0.1", "127.0.0.1:*", "localhost", "localhost:*", "[::1]", "[::1]:*", settings.public_host]
    origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*", settings.public_base_url.rstrip("/")]
    return TransportSecuritySettings(allowed_hosts=hosts, allowed_origins=origins)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, json=settings.app_env != "development")

    mcp = build_mcp(settings)
    # Stateless + JSON responses: no in-memory MCP sessions, so any instance can
    # serve any request (Cloud Run scales horizontally behind a load balancer).
    mcp_asgi = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        transport_security=_transport_security(settings),
    )
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # A mounted sub-app's lifespan doesn't run, so start MCP's session manager here.
        async with mcp.session_manager.run():
            log.info("startup", mcp_url=settings.mcp_resource_url)
            yield
        await engine.dispose()

    app = FastAPI(title="Studio Connector", version="0.1.0", lifespan=lifespan)

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    async def readyz() -> JSONResponse:
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception as exc:  # noqa: BLE001 - report any DB failure as not ready
            log.warning("readyz_db_failed", error=type(exc).__name__)
            return JSONResponse({"status": "unavailable", "database": "down"}, status_code=503)
        return JSONResponse({"status": "ok", "database": "up"})

    # Mounted last so FastAPI routes win; the MCP app only answers /mcp.
    app.mount("/", mcp_asgi)
    return app


app = create_app()
