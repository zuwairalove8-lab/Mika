#!/usr/bin/env python3
"""Generate the marketplace catalog JSON from the app's McpMarketplace.kt.

The app ships the same list; this keeps the hub's feed from drifting into a
second hand-maintained copy. Run it whenever the Kotlin catalog changes:

    python3 tools/mcp-hub/build_catalog.py > catalog.json

Connectors whose URL is computed at runtime (the Jobby sandbox entry) are
skipped: the hub cannot know a per-account address.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

SOURCE = pathlib.Path("app/src/main/java/com/wangzan101/mika/mcp/McpMarketplace.kt")

CATEGORY_LABELS = {
    "Career": ("career", "Jobs & career"),
    "Coding": ("coding", "Coding"),
    "Research": ("research", "Research"),
    "Productivity": ("productivity", "Productivity"),
    "Data": ("data", "Data & cloud"),
    "Ops": ("ops", "Ops & payments"),
}

SIGN_IN = {
    "OAuth": ("oauth", "Sign in"),
    "Token": ("token", "Access token"),
    "Open": ("open", "No sign-in"),
}

ENTRY = re.compile(r"McpConnector\((.*?)\n\s*\),", re.S)
FIELD = re.compile(r'(\w+)\s*=\s*"((?:[^"\\]|\\.)*)"')


def main() -> int:
    text = SOURCE.read_text(encoding="utf-8")
    connectors = []
    for block in ENTRY.findall(text):
        fields = dict(FIELD.findall(block))
        if "id" not in fields or "url" not in fields:
            continue  # url 由函数算出来的那一条(Jobby 沙箱),这里没有固定地址
        category = re.search(r"category\s*=\s*McpCategory\.(\w+)", block)
        sign_in = re.search(r"signIn\s*=\s*McpSignIn\.(\w+)", block)
        if not category or not sign_in:
            continue
        category_id, category_label = CATEGORY_LABELS.get(category.group(1), ("other", "Other"))
        auth_id, auth_label = SIGN_IN.get(sign_in.group(1), ("token", "Access token"))
        connectors.append({
            "id": fields["id"],
            "name": fields.get("name", ""),
            "vendor": fields.get("vendor", ""),
            "categoryId": category_id,
            "category": category_label,
            "summary": fields.get("summary", ""),
            "url": fields["url"],
            "transport": fields.get("transport", "streamable-http"),
            "readOnlyUrl": fields.get("readOnlyUrl", ""),
            "signIn": auth_label,
            "signInId": auth_id,
            "tokenHint": fields.get("tokenHint", ""),
            "docsUrl": fields.get("docsUrl", ""),
        })
    connectors.sort(key=lambda c: (c["categoryId"], c["name"]))
    json.dump({"version": 1, "source": str(SOURCE), "connectors": connectors}, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
