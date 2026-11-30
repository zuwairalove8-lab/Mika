#!/usr/bin/env python3
"""Create the Jobby cloud-worker sandbox with the largest free-plan shape.

    pip install "daytona[v0-sdk]"
    export DAYTONA_API_KEY=...        # or pass --api-key
    python3 tools/jobby-sandbox/create_sandbox.py

Prints the sandbox id and the preview URL for port 8080, which is what the app
needs (append /v1 for the model provider, /mcp for the tool server).
"""
from __future__ import annotations

import argparse
import os

from daytona import Daytona, DaytonaConfig
from daytona.v0 import CreateSandboxFromImageParams, Image, Resources

# 10 GB is the per-sandbox disk maximum on the free plan; 8 GB RAM and 4 vCPU
# are what a paid-free account is allowed. Requests above these are rejected.
CPU, MEMORY_GB, DISK_GB = 4, 8, 10


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-key", default=os.environ.get("DAYTONA_API_KEY", ""))
    parser.add_argument("--name", default="jobby-worker")
    args = parser.parse_args()
    if not args.api_key:
        raise SystemExit("set DAYTONA_API_KEY or pass --api-key")

    client = Daytona(DaytonaConfig(api_key=args.api_key))
    sandbox = client.v0.create(
        CreateSandboxFromImageParams(
            image=Image.debian_slim("3.12"),
            resources=Resources(cpu=CPU, memory=MEMORY_GB, disk=DISK_GB),
            labels={"app": "jobby", "role": "ai-worker"},
            ephemeral=False,
            auto_stop_interval=0,
            auto_delete_interval=0,
        )
    )
    print(f"sandbox: {sandbox.id}  cpu={sandbox.cpu} mem={sandbox.memory}GB disk={sandbox.disk}GB")
    # The preview proxy wants its own token; the app cannot send it on the model
    # provider, so the sandbox is made public and the gateway token is the guard.
    sandbox.set_public(True)
    preview = sandbox.get_preview_link(8080)
    print(f"preview: {preview.url}")
    print("now run: JOBBY_TOKEN=<random> bash tools/jobby-sandbox/bootstrap.sh")


if __name__ == "__main__":
    main()
