#!/usr/bin/env bash
# Jobby cloud worker bootstrap — runs INSIDE the sandbox as root.
#
#   JOBBY_TOKEN=<token> bash bootstrap.sh
#
# Two local models (jobby-agent for work, jobby-cyber for pentesting) behind one
# token-protected port: :8080 serves /v1 (OpenAI API) and /mcp (sandbox tools).
# Targets 4 vCPU / 8 GB RAM / 10 GB disk; one model resident at a time.
# Re-running is safe: models and tools that exist are kept.
set -euo pipefail

JOBBY_TOKEN="${JOBBY_TOKEN:?set JOBBY_TOKEN to a long random string}"
ROOT=/opt/jobby
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export OLLAMA_HOST=127.0.0.1:11434
export OLLAMA_MAX_LOADED_MODELS=1
export OLLAMA_NUM_PARALLEL=1
export OLLAMA_KEEP_ALIVE=20m
export OLLAMA_CONTEXT_LENGTH=8192

log() { echo "[jobby] $*"; }
mkdir -p "$ROOT" /root/jobby-workspace
printf '%s' "$JOBBY_TOKEN" > "$ROOT/token"
chmod 600 "$ROOT/token"

log "installing base packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  curl ca-certificates python3 python3-pip git nmap nikto dnsutils whois netcat-openbsd \
  unzip jq zstd procps perl libnet-ssleay-perl openssl libjson-perl >/dev/null

if ! command -v ollama >/dev/null 2>&1; then
  log "installing ollama from the GitHub release"
  curl -fL --retry 3 -o /tmp/ollama.tgz \
    https://github.com/ollama/ollama/releases/latest/download/ollama-linux-amd64.tar.zst
  tar --zstd -xf /tmp/ollama.tgz -C /usr/local
  rm -f /tmp/ollama.tgz
  for lib in cuda rocm mlx; do
    find /usr/local/lib/ollama -maxdepth 1 -name "$lib*" -exec rm -r {} + 2>/dev/null || true
  done
fi

if ! curl -fsS -m 5 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  log "starting ollama"
  nohup ollama serve >"$ROOT/ollama.log" 2>&1 &
  for _ in $(seq 1 60); do
    curl -fsS -m 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1 && break
    sleep 1
  done
fi

log "step: models"
ROOT="$ROOT" OLLAMA_HOST="$OLLAMA_HOST" bash "$HERE/bootstrap-models.sh"

log "step: pentest tools"
ROOT="$ROOT" python3 "$HERE/bootstrap_tools.py"

log "step: gateway"
ROOT="$ROOT" JOBBY_TOKEN="$JOBBY_TOKEN" python3 "$HERE/bootstrap_gateway.py"

log "done. models:"
ollama list
