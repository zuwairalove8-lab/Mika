# Jobby cloud worker (Daytona sandbox)

Two local models and a shell for the agent, running on a server instead of the
phone. The app talks to it as a normal OpenAI-compatible provider, so nothing in
the chat pipeline depends on another vendor's API.

| What | Where | Notes |
|---|---|---|
| `jobby-agent` | `POST /v1/chat/completions` | Qwen2.5-Coder-7B-Instruct Q4_K_M — the worker that plans and runs tasks |
| `jobby-cyber` | `POST /v1/chat/completions` | Qwen2.5-Coder-3B-Instruct Q4_K_M with a penetration-testing system prompt |
| sandbox tools | `POST /mcp` | `run_command`, `read_file`, `write_file`, `list_dir`, `security_toolkit` |
| health | `GET /healthz` | unauthenticated; shows which models are resident |

Everything except `/healthz` needs `Authorization: Bearer <JOBBY_TOKEN>`.

## Why it fits an 8 GB / 10 GB box

* Weights are downloaded one at a time and the GGUF is deleted right after
  `ollama create` copies it into the blob store — peak disk is ~7 GB, steady
  state ~6.8 GB of weights plus the OS.
* `OLLAMA_MAX_LOADED_MODELS=1`: switching models unloads the other, so the
  resident set stays around 3–6 GB instead of both at once.
* CUDA/ROCm/MLX payloads from the Ollama release are removed; the box is CPU-only.

## Create the sandbox

```bash
pip install "daytona[v0-sdk]"
python3 tools/jobby-sandbox/create_sandbox.py        # 4 vCPU / 8 GB / 10 GB
```

`resources` only exists on the image-based creator: the snapshot-based one
silently gives you 1 vCPU / 1 GB / 3 GB. 10 GB is the hard per-sandbox disk
maximum, and requests above it are rejected outright.

## Install the stack inside it

```bash
JOBBY_TOKEN=$(openssl rand -hex 24) bash tools/jobby-sandbox/bootstrap.sh
```

The script installs Ollama, builds both models, adds nmap, nikto (via apt),
nuclei, ffuf, sqlmap and a SecLists wordlist, then starts `gateway.py` on
`:8080`. Re-running it is safe: existing models are kept.

## Connect the app

1. In Daytona, open the sandbox and copy the preview URL for port **8080**.
2. In Jobby: Settings › Model › Add provider › **Jobby Sandbox**.
3. Base URL: `<preview-url>/v1`, API key: the `JOBBY_TOKEN` you generated.
4. Pick `jobby-agent` and save. The composer chip now lists `jobby-agent` and
   `jobby-cyber`; tap it to switch the model that answers.
5. For shell access, add an MCP server: URL `<preview-url>/mcp`, header
   `Authorization: Bearer <JOBBY_TOKEN>`.

## Notes

* The sandbox is disposable. Models, files and any tooling live until the
  sandbox is deleted; `bootstrap.sh` rebuilds it from scratch.
* The public preview URL is guarded only by the token — use a long random one,
  and delete the sandbox when you are done.
* Small local models are slow on 4 shared vCPUs (a few tokens a second) and their
  tool calls are formatted loosely; the gateway rewrites those into real
  `tool_calls` for non-streaming requests.
* `jobby-cyber` runs scans. Only point it at systems you own or have written
  permission to test.
