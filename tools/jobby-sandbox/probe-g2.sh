g2
if ! command -v nuclei >/dev/null 2>&1; then
  github_asset projectdiscovery/nuclei 'linux_amd64\.zip$' /tmp/nuclei.zip \
    && unzip -o -q /tmp/nuclei.zip -d /usr/local/bin nuclei || true
fi
command -v sqlmap >/dev/null 2>&1 || pip3 install --break-system-packages -q sqlmap || true
if ! command -v ffuf >/dev/null 2>&1; then
  github_asset ffuf/ffuf 'linux_amd64\.tar\.gz$' /tmp/ffuf.tgz \
    && tar -xzf /tmp/ffuf.tgz -C /usr/local/bin ffuf || true
fi
