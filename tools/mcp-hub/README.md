# MCP marketplace hub

Small stdlib-only service that serves the connector catalog the app's
marketplace reads, plus an MCP endpoint for browsing it.

| Endpoint | What it returns |
| --- | --- |
| `GET /healthz` | `{"ok": true, "connectors": 17, "version": 1}` |
| `GET /catalog` | the catalog JSON (same shape `build_catalog.py` writes) |
| `POST /mcp` | MCP `initialize` / `tools/list` / `tools/call`: `list_connectors`, `connector_details` |

## Run

```bash
MCP_CATALOG=/opt/mcp-hub/catalog.json MCP_PORT=8080 python3 mcp_hub.py
```

## Catalog

The feed is generated from the app's own catalog, so it never drifts into a
second hand-written copy. Regenerate and redeploy after editing
`McpMarketplace.kt`:

```bash
python3 tools/mcp-hub/build_catalog.py > /opt/mcp-hub/catalog.json
```

The Jobby sandbox entry is skipped: its URL is computed per account at runtime.

## Keepalive

`keepalive.sh` exits immediately when the port answers and restarts the hub
when it does not. Drive it from a loop:

```bash
nohup setsid bash -c 'while true; do /opt/mcp-hub/keepalive.sh; sleep 60; done' \
  >/dev/null 2>&1 </dev/null &
```

Notes:

- The base image ships no `curl` and no `ps`; the health check is a plain TCP
  connect and the scripts scan `/proc` instead.
- There is no init system (PID 1 is `daytona sleep infinity`), so the loop does
  not come back by itself after the box reboots. Run the command above once on
  the fresh box; the loop then covers hub crashes (a killed hub is back within
  a minute).
