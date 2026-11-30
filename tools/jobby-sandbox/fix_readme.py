#!/usr/bin/env python3
"""Add Jobby Sandbox to the generated provider lists in README.md and the
Chinese README. Same text `./gradlew updateReadme` writes, done here because
the READMEs are too large to send through the contents API. Idempotent."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

TARGETS = {
    "README.md": (
        "Groq, Jobby Free, Ollama, LM Studio",
        "Groq, Jobby Free, Jobby Sandbox, Ollama, LM Studio",
    ),
    "docs/readme/README.zh-CN.md": (
        "Groq、Jobby Free、Ollama、LM Studio",
        "Groq、Jobby Free、Jobby Sandbox、Ollama、LM Studio",
    ),
}


def main() -> None:
    for relative, (old, new) in TARGETS.items():
        path = ROOT / relative
        text = path.read_text(encoding="utf-8")
        if new in text:
            print(f"skip {relative}")
            continue
        if old not in text:
            sys.exit(f"anchor missing in {relative}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        print(f"patched {relative}")


if __name__ == "__main__":
    main()
