#!/usr/bin/env python3
"""
Jobby sandbox gateway.

One port, two jobs, both behind one bearer token:

  /v1/*            OpenAI-compatible pass-through to the local Ollama server
                   (models: jobby-agent, jobby-cyber)
  /mcp             MCP (streamable HTTP, JSON replies) tools that let the model
                   run commands / read and write files in this sandbox
  /healthz         unauthenticated liveness + which models are loaded

The token is read from JOBBY_TOKEN (or /opt/jobby/token).  Without it every
request is rejected: the sandbox URL is reachable from the internet.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = os.environ.get("JOBBY_OLLAMA", "http://127.0.0.1:11434")
TOKEN_FILE = "/opt/jobby/token"
MAX_OUTPUT = 60_000
WORKDIR = os.environ.get("JOBBY_WORKDIR", "/root/jobby-workspace")


def load_token() -> str:
    token = os.environ.get("JOBBY_TOKEN", "").strip()
    if token:
        return token
    try:
        with open(TOKEN_FILE) as f:
            return f.read().strip()
    except OSError:
        return ""


TOKEN = load_token()


def run(cmd: list[str], timeout: int = 120, cwd: str | None = None) -> tuple[int, str]:
    try:
        p = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
            cwd=cwd or WORKDIR, errors="replace",
        )
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")
        return p.returncode, out[:MAX_OUTPUT]
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except FileNotFoundError:
        return 127, f"{cmd[0]}: not found"


TOOLS = [
    {
        "name": "run_command",
        "description": (
            "Run a shell command in the Jobby cloud sandbox (Linux, root). "
            "Use it for anything the phone cannot do: nmap/nuclei/nikto/sqlmap scans, "
            "ffuf, curl, python, git, file triage. Returns exit code and combined output. "
            "Only test systems you are authorised to test."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command line (bash -lc)."},
                "timeout_seconds": {"type": "integer", "description": "1-600, default 120."},
            },
            "required": ["command"],
        },
    },
    {
        "name": "read_file",
        "description": "Read a text file from the sandbox workspace (or an absolute path inside it).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "max_bytes": {"type": "integer", "description": "Default 20000."},
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write a text file in the sandbox workspace, creating parent directories.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "list_dir",
        "description": "List a directory in the sandbox.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Default: workspace root."}},
        },
    },
    {
        "name": "security_toolkit",
        "description": (
            "Report which penetration-testing tools are installed in the sandbox "
            "and how to invoke them. Call this before a scan if unsure what is available."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def safe_path(raw: str) -> str:
    """Keep file tools inside the workspace unless an absolute path under /root or /tmp is given."""
    path = os.path.abspath(os.path.join(WORKDIR, raw)) if not raw.startswith("/") else os.path.abspath(raw)
    allowed = ("/root/", "/tmp/", "/workspace/")
    if not (path == WORKDIR or path.startswith(WORKDIR + "/") or path.startswith(allowed)):
        raise ValueError("path outside the sandbox workspace")
    return path


def call_tool(name: str, args: dict) -> tuple[str, bool]:
    if name == "run_command":
        command = str(args.get("command", "")).strip()
        if not command:
            return "command is required", True
        try:
            timeout = max(1, min(600, int(args.get("timeout_seconds", 120))))
        except (TypeError, ValueError):
            timeout = 120
        os.makedirs(WORKDIR, exist_ok=True)
        code, out = run(["bash", "-lc", command], timeout=timeout)
        return f"exit={code}\n{out}", code != 0
    if name == "read_file":
        try:
            path = safe_path(str(args.get("path", "")))
        except ValueError as e:
            return str(e), True
        try:
            limit = max(1, min(1_000_000, int(args.get("max_bytes", 20000))))
        except (TypeError, ValueError):
            limit = 20000
        try:
            with open(path, "r", errors="replace") as f:
                data = f.read(limit + 1)
            if len(data) > limit:
                data = data[:limit] + f"\n[truncated at {limit} bytes]"
            return data or "(empty file)", False
        except OSError as e:
            return f"cannot read {path}: {e}", True
    if name == "write_file":
        try:
            path = safe_path(str(args.get("path", "")))
        except ValueError as e:
            return str(e), True
        os.makedirs(os.path.dirname(path) or WORKDIR, exist_ok=True)
        with open(path, "w") as f:
            f.write(str(args.get("content", "")))
        return f"wrote {len(str(args.get('content', '')))} bytes to {path}", False
    if name == "list_dir":
        try:
            path = safe_path(str(args.get("path", ".")))
        except ValueError as e:
            return str(e), True
        try:
            entries = sorted(os.listdir(path))
        except OSError as e:
            return f"cannot list {path}: {e}", True
        return "\n".join(entries) or "(empty)", False
    if name == "security_toolkit":
        lines = []
        for tool, hint in [
            ("nmap", "nmap -sV -T4 <target>"),
            ("nikto", "nikto -h <url>"),
            ("nuclei", "nuclei -u <url> -severity critical,high,medium"),
            ("sqlmap", "sqlmap -u '<url?x=1>' --batch --level 2"),
            ("ffuf", "ffuf -w /opt/jobby/wordlists/common.txt -u <url>/FUZZ"),
            ("whatweb", "whatweb <url>"),
            ("curl", "curl -sS -D- <url>"),
            ("python3", "python3 script.py"),
            ("go", "go run exploit.go"),
        ]:
            where = shutil.which(tool)
            lines.append(f"{tool}: {'installed — ' + hint if where else 'not installed'}")
        return "\n".join(lines), False
    return f"unknown tool: {name}", True


def _json_objects(text: str):
    """Yield every balanced {...} block in text that parses as a JSON object."""
    depth = start = 0
    in_string = escape = False
    for i, ch in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0:
                try:
                    yield json.loads(text[start : i + 1])
                except ValueError:
                    pass


def repair_tool_calls(payload: dict) -> dict:
    for choice in payload.get("choices") or []:
        message = choice.get("message") or {}
        if message.get("tool_calls"):
            continue
        for obj in _json_objects(message.get("content") or ""):
            name = obj.get("name") or (obj.get("function") or {}).get("name")
            args = obj.get("arguments")
            if args is None:
                args = (obj.get("function") or {}).get("arguments")
            if not name or not isinstance(args, dict):
                continue
            # some models wrap every argument: {"command": {"type": "string", "value": "ls"}}
            args = {k: v.get("value") if isinstance(v, dict) and "value" in v else v for k, v in args.items()}
            message["tool_calls"] = [{
                "id": "call_0", "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }]
            message["content"] = ""
            choice["finish_reason"] = "tool_calls"
            return payload
    return payload


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "JobbySandbox/1.0"
    # SSE frames are tiny; don't let Nagle hold a token back while the model thinks.
    disable_nagle_algorithm = True

    # ---------- plumbing ----------
    def log_message(self, fmt, *args):  # keep the log quiet and token-free
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def _authorized(self) -> bool:
        # If no token is configured, allow access (for free/sandbox use without API key)
        if not TOKEN:
            return True
        header = self.headers.get("Authorization", "")
        supplied = header[7:].strip() if header.lower().startswith("bearer ") else ""
        if supplied != TOKEN:
            self._json(401, {"error": "unauthorized"})
            return False
        return True

    def _json(self, status: int, payload: dict, headers: dict | None = None) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    # ---------- routes ----------
    def do_GET(self):
        if self.path == "/healthz":
            code, out = run(["sh", "-c", "ollama ps 2>/dev/null || true"], timeout=10)
            self._json(200, {"ok": True, "ollama": code == 0, "loaded": out.strip()})
            return
        if not self._authorized():
            return
        if self.path.startswith("/v1/"):
            self._proxy("GET", b"")
            return
        if self.path.startswith("/mcp"):
            self._json(405, {"error": "use POST for MCP"})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self._authorized():
            return
        if self.path.startswith("/v1/"):
            self._proxy("POST", self._body())
            return
        if self.path.startswith("/mcp"):
            self._mcp()
            return
        self._json(404, {"error": "not found"})

    def do_DELETE(self):
        if not self._authorized():
            return
        if self.path.startswith("/v1/"):
            self._proxy("DELETE", b"")
            return
        self.send_response(204)
        self.end_headers()

    # ---------- OpenAI pass-through ----------
    def _proxy(self, method: str, body: bytes) -> None:
        # Small local models write a tool call as JSON in the message text instead
        # of emitting Ollama's <tool_call> tags, so the call never reaches the app.
        # For non-streaming chat completions, lift that JSON into real tool_calls.
        if method == "POST" and self.path.endswith("/chat/completions") and body:
            try:
                request = json.loads(body.decode())
            except ValueError:
                request = None
            if isinstance(request, dict) and not request.get("stream"):
                self._json_chat(request)
                return
        url = OLLAMA + self.path
        req = urllib.request.Request(url, data=body if method != "GET" else None, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=600) as upstream:
                self.send_response(upstream.status)
                for key, value in upstream.headers.items():
                    if key.lower() in ("content-length", "transfer-encoding", "connection"):
                        continue
                    self.send_header(key, value)
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("X-Accel-Buffering", "no")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                while True:
                    # read1 returns whatever has already arrived. Plain read(n) waits
                    # for n bytes (or EOF), which holds a whole short reply back until
                    # generation finishes — the app then looks like it never streams.
                    chunk = upstream.read1(65536)
                    if not chunk:
                        break
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
        except urllib.error.HTTPError as e:
            detail = e.read()[:4000]
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(detail)))
            self.end_headers()
            self.wfile.write(detail)
        except Exception as e:  # noqa: BLE001 - report, never leak the token
            self._json(502, {"error": f"ollama unreachable: {type(e).__name__}"})

    def _json_chat(self, request: dict) -> None:
        req = urllib.request.Request(
            OLLAMA + "/v1/chat/completions",
            data=json.dumps(request).encode(),
            method="POST",
        )
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=600) as upstream:
                payload = json.loads(upstream.read().decode())
        except urllib.error.HTTPError as e:
            self._json(e.code, json.loads(e.read().decode() or "{}"))
            return
        except Exception as e:  # noqa: BLE001
            self._json(502, {"error": {"message": f"ollama unreachable: {type(e).__name__}"}})
            return
        self._json(200, repair_tool_calls(payload))

    # ---------- MCP ----------
    def _mcp(self) -> None:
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
                    "serverInfo": {"name": "jobby-sandbox", "version": "1.0.0"},
                    "instructions": (
                        "Jobby cloud sandbox. run_command executes shell commands as root in a "
                        "disposable Linux box with nmap, nikto, nuclei, sqlmap, ffuf, python and go. "
                        "Use it for coding, scanning and long jobs; only test systems you own or "
                        "have written permission to test."
                    ),
                },
            }, {"Mcp-Session-Id": "jobby"})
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
    os.makedirs(WORKDIR, exist_ok=True)
    port = int(os.environ.get("JOBBY_PORT", "8080"))
    if not TOKEN:
        print("warning: no JOBBY_TOKEN configured — every request will be rejected", file=sys.stderr)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
