"""Loads the single-file widget build (widget/dist/studio.html)."""

from __future__ import annotations

from pathlib import Path

# Version the URI: hosts (ChatGPT especially) cache ui:// templates, so a
# breaking widget change ships under a new URI instead of fighting the cache.
WIDGET_URI = "ui://studio/widget-v1.html"

_FALLBACK = (
    '<!doctype html><html><head><meta charset="utf-8"><title>Studio Connector</title></head>'
    '<body style="font-family:system-ui;padding:16px">'
    "Widget not built. Run <code>npm run build</code> in <code>widget/</code>.</body></html>"
)


def load_widget_html(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else _FALLBACK
