"""Speaks raw JSON-RPC over Streamable HTTP, i.e. exactly what ChatGPT/Claude/Grok send."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from app.mcp.widget import WIDGET_URI

HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
APP_MIME = "text/html;profile=mcp-app"


def rpc(client: TestClient, method: str, params: dict[str, Any] | None = None, **headers: str) -> dict[str, Any]:
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    resp = client.post("/mcp", json=body, headers={**HEADERS, **headers})
    assert resp.status_code == 200, resp.text
    data: dict[str, Any] = resp.json()
    assert "error" not in data, data
    return data["result"]  # type: ignore[no-any-return]


def initialize(client: TestClient) -> dict[str, Any]:
    return rpc(
        client,
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": [APP_MIME]}}},
            "clientInfo": {"name": "pytest", "version": "0"},
        },
    )


def test_initialize_returns_server_info_and_tools_capability(client: TestClient) -> None:
    # Note: under protocol 2025-11-25 ServerCapabilities has no `extensions` field, so
    # MCP Apps support is signalled per tool via _meta.ui.resourceUri (tested below).
    result = initialize(client)
    assert result["serverInfo"]["name"] == "studio-connector"
    assert "tools" in result["capabilities"]


def test_hello_tool_links_widget_and_has_annotations(client: TestClient) -> None:
    initialize(client)
    tools = {t["name"]: t for t in rpc(client, "tools/list")["tools"]}
    hello = tools["hello"]
    assert hello["_meta"]["ui"]["resourceUri"] == WIDGET_URI
    assert hello["annotations"]["readOnlyHint"] is True
    assert hello["annotations"]["destructiveHint"] is False


def test_widget_resource_is_mcp_app_html(client: TestClient) -> None:
    initialize(client)
    contents = rpc(client, "resources/read", {"uri": WIDGET_URI})["contents"]
    assert contents[0]["mimeType"] == APP_MIME
    assert contents[0]["text"].lstrip().lower().startswith("<!doctype html>")


def test_hello_returns_text_and_structured_content(client: TestClient) -> None:
    initialize(client)
    result = rpc(client, "tools/call", {"name": "hello", "arguments": {"name": "Ayaz"}})
    assert result.get("isError") is not True
    assert result["content"][0]["text"] == "Hello, Ayaz! Studio Connector is connected."
    assert result["structuredContent"]["message"].startswith("Hello, Ayaz!")


def test_unknown_host_header_is_rejected(client: TestClient) -> None:
    # DNS-rebinding protection: a Host we don't serve must not reach the MCP server.
    resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={**HEADERS, "Host": "evil.example.com"},
    )
    assert resp.status_code in (400, 403, 421)
