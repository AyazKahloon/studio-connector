"""The MCP server: tools plus the ui:// widget resource (MCP Apps extension)."""

from __future__ import annotations

from datetime import UTC, datetime

from mcp.server.apps import Apps
from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations

from app.config import Settings
from app.mcp.widget import WIDGET_URI, load_widget_html

SERVER_INSTRUCTIONS = (
    "Studio Connector creates social-media content (captions, hashtags, carousel slides) "
    "and shows it in an interactive studio widget."
)


def build_mcp(settings: Settings) -> MCPServer:
    apps = Apps()

    @apps.tool(
        resource_uri=WIDGET_URI,
        name="hello",
        title="Say hello",
        description=(
            "Connectivity check for Studio Connector. Greets the given name and shows the "
            "studio widget. Use only when the user asks to test or say hello to Studio Connector."
        ),
        annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False),
        # ChatGPT-only status text while the tool runs; other hosts ignore unknown _meta keys.
        meta={
            "openai/toolInvocation/invoking": "Saying hello…",
            "openai/toolInvocation/invoked": "Said hello",
        },
    )
    def hello(name: str = "world") -> CallToolResult:
        message = f"Hello, {name}! Studio Connector is connected."
        return CallToolResult(
            # What the model reads (and all a text-only host like Grok shows).
            content=[TextContent(text=message)],
            # What the widget renders; also visible to the model.
            structured_content={"message": message, "served_at": datetime.now(UTC).isoformat()},
        )

    apps.add_html_resource(
        WIDGET_URI,
        load_widget_html(settings.widget_html_path),
        name="studio-widget",
        title="Studio Connector",
        description="Interactive studio: brief, progress, preview and publish.",
        prefers_border=True,
    )

    return MCPServer(
        name="studio-connector",
        title="Studio Connector",
        version="0.1.0",
        instructions=SERVER_INSTRUCTIONS,
        extensions=[apps],
    )
