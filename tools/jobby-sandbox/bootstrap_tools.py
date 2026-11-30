#!/usr/bin/env python3
"""Install the pentest tools jobby-cyber uses.

Called by bootstrap.sh after apt and ollama are in place. Plain urllib so the
sandbox needs nothing beyond python3 from the base image.
"""
import os
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile

ROOT = os.environ.get("ROOT", "/opt/jobby")
GH = "https://github.com/"


def log(msg):
    print("[jobby] " + msg, flush=True)


def have(tool):
    return shutil.which(tool) is not None


def latest_tag(repo):
    req = urllib.request.Request(GH + repo + "/releases/latest", method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.geturl().rstrip("/").rsplit("/", 1)[-1]


def download(url, path):
    with urllib.request.urlopen(url, timeout=600) as r, open(path, "wb") as f:
        shutil.copyfileobj(r, f)


def install_nuclei():
    tag = latest_tag("projectdiscovery/nuclei")
    tmp = "/tmp/nuclei.zip"
    version = tag.lstrip("v")
    download(GH + "projectdiscovery/nuclei/releases/download/" + tag +
             "/nuclei_" + version + "_linux_amd64.zip", tmp)
    with zipfile.ZipFile(tmp) as zf:
        with zf.open("nuclei") as src, open("/usr/local/bin/nuclei", "wb") as dst:
            shutil.copyfileobj(src, dst)
    os.chmod("/usr/local/bin/nuclei", 0o755)


def install_ffuf():
    tag = latest_tag("ffuf/ffuf")
    tmp = "/tmp/ffuf.tgz"
    version = tag.lstrip("v")
    download(GH + "ffuf/ffuf/releases/download/" + tag +
             "/ffuf_" + version + "_linux_amd64.tar.gz", tmp)
    with tarfile.open(tmp) as tf:
        member = next(m for m in tf.getmembers() if m.name.endswith("ffuf"))
        data = tf.extractfile(member).read()
    with open("/usr/local/bin/ffuf", "wb") as f:
        f.write(data)
    os.chmod("/usr/local/bin/ffuf", 0o755)


def main():
    if not have("nuclei"):
        log("installing nuclei")
        try:
            install_nuclei()
        except Exception as exc:
            log("nuclei failed: %s" % exc)
    if not have("ffuf"):
        log("installing ffuf")
        try:
            install_ffuf()
        except Exception as exc:
            log("ffuf failed: %s" % exc)
    if not have("sqlmap"):
        log("installing sqlmap")
        subprocess.run(["pip3", "install", "--break-system-packages", "-q", "sqlmap"], check=False)
    os.makedirs(ROOT + "/wordlists", exist_ok=True)
    wordlist = ROOT + "/wordlists/common.txt"
    if not (os.path.exists(wordlist) and os.path.getsize(wordlist) > 0):
        log("fetching a wordlist")
        try:
            download(GH + "danielmiessler/SecLists/raw/master/Discovery/Web-Content/common.txt", wordlist)
        except Exception as exc:
            log("wordlist failed: %s" % exc)
    for tool in ("nmap", "nikto", "nuclei", "sqlmap", "ffuf"):
        log(("ok: " if have(tool) else "missing: ") + tool)


if __name__ == "__main__":
    main()
