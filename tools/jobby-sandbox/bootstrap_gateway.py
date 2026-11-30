#!/usr/bin/env python3
"""Start the token-protected gateway on :8080. Called by bootstrap.sh."""
import os
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = os.environ.get("ROOT", "/opt/jobby")
HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.environ.get("JOBBY_TOKEN", "")
if not TOKEN:
    sys.exit("JOBBY_TOKEN is not set")


def log(msg):
    print("[jobby] " + msg, flush=True)


gateway = os.path.join(ROOT, "gateway.py")
if not os.path.exists(gateway):
    bundled = os.path.join(HERE, "gateway.py")
    if os.path.exists(bundled):
        shutil.copyfile(bundled, gateway)
if not os.path.exists(gateway):
    sys.exit("gateway.py not found next to this script and not in " + ROOT)

pid_file = os.path.join(ROOT, "gateway.pid")
if os.path.exists(pid_file):
    try:
        os.kill(int(open(pid_file).read().strip()), 15)
    except Exception:
        pass
    os.remove(pid_file)

env = dict(os.environ, JOBBY_TOKEN=TOKEN, JOBBY_PORT="8080")
log_file = open(os.path.join(ROOT, "gateway.log"), "ab")
proc = subprocess.Popen(["python3", gateway], stdout=log_file, stderr=log_file,
                        env=env, start_new_session=True)
open(pid_file, "w").write(str(proc.pid))

for _ in range(20):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8080/healthz", timeout=2) as r:
            log("gateway healthy on :8080")
            log(r.read().decode("utf-8", "replace"))
            break
    except Exception:
        time.sleep(0.5)
else:
    sys.exit("gateway did not answer /healthz; see " + ROOT + "/gateway.log")
