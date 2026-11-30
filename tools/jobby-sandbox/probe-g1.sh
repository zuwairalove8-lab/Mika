g1
mkdir -p "$ROOT/wordlists"
curl -fsSL -o "$ROOT/wordlists/common.txt" \
  https://raw.githubusercontent.com/danielmiessler/SecLists/master/Discovery/Web-Content/common.txt || true
