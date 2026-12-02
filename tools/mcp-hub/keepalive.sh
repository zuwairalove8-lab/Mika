#!/bin/bash
# Keeps the MCP marketplace hub reachable. The base image has no curl, so the
# health check is a plain TCP connect to the listening port; a loop runs this
# once a minute (see install: while true; do keepalive.sh; sleep 60; done).
set -u
ROOT=/opt/mcp-hub
PORT=8080

hub_up() {
  python3 - <<'PY' >/dev/null 2>&1
import socket, sys
try:
    socket.create_connection(("127.0.0.1", 8080), 3).close()
except OSError:
    sys.exit(1)
PY
}

if hub_up; then exit 0; fi

for pid in $(python3 - <<'PY'
import glob
for path in glob.glob('/proc/[0-9]*'):
    try:
        cmd = open(path + '/cmdline', 'rb').read().split(b'\0')
    except OSError:
        continue
    if len(cmd) > 1 and cmd[1].endswith(b'mcp_hub.py'):
        print(path.split('/')[-1])
PY
); do kill "$pid" 2>/dev/null; done
sleep 1

cd "$ROOT" || exit 0
MCP_CATALOG="$ROOT/catalog.json" MCP_PORT="$PORT" \
  nohup setsid python3 "$ROOT/mcp_hub.py" >>"$ROOT/hub.log" 2>&1 </dev/null &
echo "$(date -u) restarted" >> "$ROOT/keepalive.log"
