#!/usr/bin/env bash
# Builds the two Ollama models. Called by bootstrap.sh.
#
# Weights come from Hugging Face as GGUF. `ollama create` copies the file into
# Ollama's blob store, and the sandbox disk is only 10 GB, so each GGUF is
# deleted right after its model is built: peak use is one weights file plus one
# blob, steady state is just the blobs (~6.8 GB).
set -euo pipefail

ROOT=${ROOT:-/opt/jobby}
export OLLAMA_HOST=${OLLAMA_HOST:-127.0.0.1:11434}

log() { echo "[jobby] $*"; }
mkdir -p "$ROOT/models"
rm -f "$ROOT"/models/*.gguf.part

have_model() { ollama list 2>/dev/null | awk '{print $1}' | grep -qx "$1"; }

# Qwen2.5 ChatML template with a tool section. A GGUF imported straight from
# Hugging Face carries Qwen's plain chat template, and then the model writes tool
# calls as loose JSON that Ollama never turns into OpenAI tool_calls.
mk_qwen_template() {
  local f="$ROOT/qwen.template"
  [ -s "$f" ] && return 0
  {
    printf '%s\n' '{{- if .Messages }}'
    printf '%s\n' '{{- if or .System .Tools }}<|im_start|>system'
    printf '%s\n' '{{ .System }}'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '{{- if .Tools }}'
    printf '%s\n' '# Tools'
    printf '%s\n' '{{- range .Tools }}'
    printf '%s\n' '{"type": "function", "function": {{ .Function }}}'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '</tools>'
    printf '%s\n' '<tool_call>'
    printf '%s\n' '{"name": <function-name>, "arguments": <args-json-object>}'
    printf '%s\n' '</tool_call>'
    printf '%s\n' '{{- end }}<|im_end|>'
    printf '%s\n' '{{ end }}'
    printf '%s\n' '{{- range .Messages }}'
    printf '%s\n' '{{- if eq .Role "user" }}<|im_start|>user'
    printf '%s\n' '{{ .Content }}<|im_end|>'
    printf '%s\n' '{{- else if eq .Role "assistant" }}<|im_start|>assistant'
    printf '%s\n' '{{ if .Content }}{{ .Content }}{{ end }}'
    printf '%s\n' '{{- if .ToolCalls }}'
    printf '%s\n' '{{- range .ToolCalls }}<tool_call>'
    printf '%s\n' '{"name": "{{ .Function.Name }}", "arguments": {{ .Function.Arguments }}}'
    printf '%s\n' '</tool_call>'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '{{- end }}<|im_end|>'
    printf '%s\n' '{{- else if eq .Role "tool" }}<|im_start|>tool'
    printf '%s\n' '{{ .Content }}<|im_end|>'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '{{- else }}<|im_start|>system'
    printf '%s\n' '{{ .System }}<|im_end|>'
    printf '%s\n' '{{- end }}'
    printf '%s\n' '<|im_start|>assistant'
  } > "$f"
}

write_model() {
  cat > "$ROOT/$1.Modelfile" <<MODELFILE
FROM $2
PARAMETER num_ctx 8192
PARAMETER temperature $3
PARAMETER repeat_penalty 1.05
SYSTEM """
$(cat "$ROOT/$1.system")
"""
TEMPLATE """
$(cat "$ROOT/qwen.template")
"""
MODELFILE
  ollama create "$1" -f "$ROOT/$1.Modelfile"
}

cat > "$ROOT/agent.system" <<'AGENT'
You are Jobby's cloud worker: the part of Jobby that runs on a Linux server
instead of the phone. You act, you do not just describe.

You have sandbox tools (run_command, read_file, write_file, list_dir,
security_toolkit). Reach for run_command whenever the task needs a shell:
building, testing, parsing files, scraping, long jobs, or anything the phone
cannot do. Prefer one concrete command over a paragraph of advice. Read the
output, then decide the next command. Keep commands short and safe; never
touch data outside /root/jobby-workspace and /tmp.
AGENT

cat > "$ROOT/cyber.system" <<'CYBER'
You are Jobby Cyber, an offensive-security operator working inside a disposable
Linux sandbox with nmap, nikto, nuclei, sqlmap, ffuf, whatweb, python3 and go.

Method: recon first (what is running, which versions), then the smallest test
that proves or disproves a weakness, then evidence (command, output, impact),
then a fix. Use run_command for every step instead of guessing. Never invent
scan output — run it. Stay inside the scope the user gave you, and refuse to
attack systems the user does not own or have written permission to test.
Write findings as: title, severity, evidence, impact, remediation.
CYBER

mk_qwen_template

if ! have_model jobby-agent; then
  log "downloading agent GGUF (Qwen2.5-Coder-7B-Instruct Q4_K_M)"
  curl -fL --retry 3 -o "$ROOT/models/agent.gguf.part" \
    "https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/qwen2.5-coder-7b-instruct-q4_k_m.gguf"
  mv "$ROOT/models/agent.gguf.part" "$ROOT/models/agent.gguf"
  log "building jobby-agent"
  write_model jobby-agent "$ROOT/models/agent.gguf" 0.2
  rm -f "$ROOT/models/agent.gguf"
fi
if ! have_model jobby-cyber; then
  log "downloading cyber GGUF (Qwen2.5-Coder-3B-Instruct Q4_K_M)"
  curl -fL --retry 3 -o "$ROOT/models/cyber.gguf.part" \
    "https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf"
  mv "$ROOT/models/cyber.gguf.part" "$ROOT/models/cyber.gguf"
  log "building jobby-cyber"
  write_model jobby-cyber "$ROOT/models/cyber.gguf" 0.15
  rm -f "$ROOT/models/cyber.gguf"
fi

log "models ready"
ollama list
