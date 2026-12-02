#!/usr/bin/env python3
"""MCP marketplace hub.

One small stdlib-only service, meant to run in a tiny cloud box and be reachable
from the app:

  GET  /healthz    liveness + how many connectors the catalog has
  GET  /catalog    the connector catalog as JSON (the app's marketplace feed)
  POST /mcp        MCP (JSON replies) tools to browse that catalog:
                   list_connectors, connector_details

The catalog itself is generated from the app's own McpMarketplace.kt by
build_catalog.py, so the hub never holds a second hand-written copy.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CATALOG_FILE = os.environ.get("MCP_CATALOG", "/opt/mcp-hub/catalog.json")
PORT = int(os.environ.get("MCP_PORT", "8080"))


def load_catalog() -> dict:
    try:
        with open(CATALOG_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as exc:  # 目录没生成好也要能说出原因
        return {"version": 0, "error": f"catalog unavailable: {type(exc).__name__}", "connectors": []}


TOOLS = [
    {
        "name": "list_connectors",
        "description": "List the MCP connectors available in the marketplace, optionally only one category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Category id, e.g. coding, research, data."},
            },
        },
    },
    {
        "name": "connector_details",
        "description": "Full record for one connector: URL, transport, sign-in method and documentation link.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Connector id, e.g. github."}},
            "required": ["id"],
        },
    },
]


def call_tool(name: str, arguments: dict) -> tuple[str, bool]:
    catalog = load_catalog()
    connectors = catalog.get("connectors") or []
    if name == "list_connectors":
        wanted = str(arguments.get("category") or "").strip().lower()
        rows = [c for c in connectors if not wanted or str(c.get("categoryId", "")).lower() == wanted]
        if not rows:
            return f"no connectors for category {wanted!r}", False
        lines = [f"{c['id']}\t{c['name']}\t{c['category']}\t{c['signIn']}\t{c['url']}" for c in rows]
        return "\n".join(lines), False
    if name == "connector_details":
        wanted = str(arguments.get("id") or "").strip().lower()
        for connector in connectors:
            if str(connector.get("id", "")).lower() == wanted:
                return json.dumps(connector, indent=2, ensure_ascii=False), False
        return f"unknown connector: {wanted}", True
    return f"unknown tool: {name}", True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "McpHub/1.0"
    disable_nagle_algorithm = True

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def do_GET(self):
        if self.path.startswith("/healthz"):
            catalog = load_catalog()
            self._json(200, {"ok": True, "connectors": len(catalog.get("connectors") or []), "version": catalog.get("version")})
            return
        if self.path.startswith("/catalog"):
            self._json(200, load_catalog())
            return
        if self.path == "/" or self.path.startswith("/?"):
            self._json(200, {
                "name": "MCP marketplace hub",
                "endpoints": {"healthz": "/healthz", "catalog": "/catalog", "mcp": "POST /mcp"},
            })
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/mcp"):
            self._json(404, {"error": "not found"})
            return
        try:
            message = json.loads(self._body().decode() or "{}")
        except ValueError:
            self._json(400, {"jsonrpc": "2.0", "error": {"code": -32700, "message": "parse error"}, "id": None})
            return
        method = message.get("method")
        msg_id = message.get("id")
        if method == "initialize":
            self._json(200, {
                "jsonrpc": "2.0", "id": msg_id,
                "result": {
                    "protocolVersion": message.get("params", {}).get("protocolVersion", "2025-03-26"),
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "mcp-marketplace", "version": "1.0.0"},
                    "instructions": (
                        "MCP connector marketplace. list_connectors shows what the app can install; "
                        "connector_details gives the endpoint and sign-in method for one of them."
                    ),
                },
            })
            return
        if method in ("notifications/initialized", "notifications/cancelled"):
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "tools/list":
            self._json(200, {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}})
            return
        if method == "tools/call":
            params = message.get("params") or {}
            text, is_error = call_tool(str(params.get("name", "")), params.get("arguments") or {})
            self._json(200, {
                "jsonrpc": "2.0", "id": msg_id,
                "result": {"content": [{"type": "text", "text": text}], "isError": is_error},
            })
            return
        if method == "ping":
            self._json(200, {"jsonrpc": "2.0", "id": msg_id, "result": {}})
            return
        self._json(200, {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "method not found"}})


def main() -> None:
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
