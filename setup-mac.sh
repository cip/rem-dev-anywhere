#!/bin/bash
# Read-only by default. Never change SSH, firewalls, provider or tunnel settings.
set -eu
[[ "$(uname -s)" == Darwin ]] || { echo "Run on the Mac."; exit 1; }
case "${1:-}" in
    ""|--start) ;;
    *) echo "Usage: bash setup-mac.sh [--start]"; exit 2 ;;
esac
for tool in opencode ssh-keygen curl; do
    command -v "$tool" >/dev/null || { echo "Missing: $tool"; exit 1; }
done
if [[ "${1:-}" == --start ]]; then
    opencode service start
fi
code=$(curl --noproxy '*' -so /dev/null -w '%{http_code}' --max-time 4 http://127.0.0.1:4096/api/info || true)
echo "OpenCode loopback: HTTP $code"
[[ "$code" == 200 || "$code" == 401 ]]
