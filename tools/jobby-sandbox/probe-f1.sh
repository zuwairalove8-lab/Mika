f1
url=$(curl -fsSL -m 30 "https://api.github.com/repos/$1/releases/latest" \
  | jq -r --arg re "$2" '.assets[] | select(.name | test($re)) | .browser_download_url' | head -1)
