f2
[ -f "$ROOT/gateway.pid" ] && kill "$(cat "$ROOT/gateway.pid")" 2>/dev/null || true
JOBBY_TOKEN="$JOBBY_TOKEN" JOBBY_PORT=8080 nohup python3 "$ROOT/gateway.py" >"$ROOT/gateway.log" 2>&1 &
echo $! > "$ROOT/gateway.pid"
curl -fsS -m 5 http://127.0.0.1:8080/healthz >/dev/null
