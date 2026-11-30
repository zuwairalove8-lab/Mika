#!/usr/bin/env python3
"""Point the Jobby Sandbox preset at the sandbox preview URL and give it an
allowance route.

AllowanceRouteTest pins two rules that a 127.0.0.1:8080 preset breaks: loopback
:8080 must not be treated as self-hosted, and every remote preset needs a usage
dashboard. One-shot; idempotent.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PRESETS = ROOT / "app/src/main/java/com/wangzan101/mika/settings/ProviderPresets.kt"
ROUTES = ROOT / "app/src/main/java/com/wangzan101/mika/settings/AllowanceRoute.kt"

OLD_PRESET = (
    '        // Jobby 自己的云端工人:两台本地模型跑在云沙箱里(jobby-agent 干活、jobby-cyber 渗透),\n'
    '        // 按 tools/jobby-sandbox 建好后把这里的地址改成沙箱的预览地址(网关 /v1),Key 填网关令牌\n'
    '        ProviderPreset("Jobby Sandbox", ProviderConfig.Kind.OpenAiCompat, "http://127.0.0.1:8080/v1", caps(context = 8_192),\n'
    '            selfHosted = true, defaultModel = "jobby-agent"),\n'
)
NEW_PRESET = (
    '        // Jobby 自己的云端工人:两台本地模型跑在云沙箱里(jobby-agent 干活、jobby-cyber 渗透),\n'
    '        // 地址是沙箱预览地址的网关 /v1(见 tools/jobby-sandbox);沙箱换了就把这里改成新的,Key 填网关令牌\n'
    '        ProviderPreset("Jobby Sandbox", ProviderConfig.Kind.OpenAiCompat,\n'
    '            "https://8080-a3ad7b3c-1db7-4e4e-8d83-4191ef1899fd.daytonaproxy01.net/v1", caps(context = 8_192),\n'
    '            defaultModel = "jobby-agent"),\n'
)

OLD_ROUTE = '                "Jobby Free" -> AllowanceRoute(dashboard = "https://pollinations.ai/")\n'
NEW_ROUTE = OLD_ROUTE + '                "Jobby Sandbox" -> AllowanceRoute(dashboard = "https://app.daytona.io/dashboard")\n'


def patch(path: pathlib.Path, old: str, new: str, marker: str) -> None:
    text = path.read_text(encoding="utf-8")
    if marker in text:
        print(f"skip {path.name}")
        return
    if old not in text:
        sys.exit(f"anchor missing in {path.name}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"patched {path.name}")


def main() -> None:
    patch(PRESETS, OLD_PRESET, NEW_PRESET, "https://8080-a3ad7b3c")
    patch(ROUTES, OLD_ROUTE, NEW_ROUTE, '"Jobby Sandbox" ->')


if __name__ == "__main__":
    main()
