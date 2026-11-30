#!/usr/bin/env bash
set -euo pipefail

ROOT=/opt/jobby
export OLLAMA_HOST=127.0.0.1:11434
export OLLAMA_MAX_LOADED_MODELS=1
export OLLAMA_NUM_PARALLEL=1
export OLLAMA_KEEP_ALIVE=20m
export OLLAMA_CONTEXT_LENGTH=8192

log() { echo "[jobby] $*"; }
mkdir -p "$ROOT" /root/jobby-workspace

log "installing base packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  curl ca-certificates python3 python3-pip git nmap dnsutils whois netcat-openbsd unzip jq zstd procps \
  perl libnet-ssleay-perl openssl libjson-perl >/dev/null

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
