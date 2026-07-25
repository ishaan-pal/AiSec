#!/usr/bin/env bash
# One-time setup for self-hosted production on this machine (WSL/Linux).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== AISec production install (this machine as server) ==="
echo ""

missing=0
for cmd in redis-server curl npm; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing: $cmd"
    missing=1
  fi
done
if [[ ! -x "$ROOT/.venv/bin/uvicorn" ]]; then
  echo "Missing: Python venv — run: uv sync"
  missing=1
fi
if [[ $missing -eq 1 ]]; then
  echo ""
  echo "Install on Ubuntu/WSL: sudo apt update && sudo apt install -y redis-server curl"
  echo "Then: uv sync && cd frontend && npm ci"
  exit 1
fi

if ! command -v caddy >/dev/null 2>&1; then
  echo "Installing Caddy (reverse proxy + automatic HTTPS)..."
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq
    sudo apt-get install -y debian-keyring debian-archive-keyring apt-transport-https curl
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
    sudo apt-get update -qq
    sudo apt-get install -y caddy
  else
    echo "Install Caddy manually: https://caddyserver.com/docs/install"
    exit 1
  fi
fi

echo "Caddy: $(caddy version | head -1)"

if [[ -z "${AISEC_DOMAIN:-}" ]] && [[ -f "$ROOT/.env" ]]; then
  # shellcheck disable=SC1091
  source "$ROOT/.env"
fi
if [[ -z "${AISEC_DOMAIN:-}" ]]; then
  echo ""
  echo "Add to .env (see deploy/production.env.example):"
  echo "  AISEC_DOMAIN=aizen.dev"
  echo "  AISEC_CORS_ORIGINS=https://aizen.dev,https://www.aizen.dev"
fi

bash "$ROOT/scripts/prod-build-frontend.sh"

echo ""
echo "=== Install complete ==="
echo "Next:"
echo "  1. DNS A record → your home public IP"
echo "  2. Router: forward TCP 80 and 443 to this PC"
echo "  3. WSL: run deploy/wsl-forward-ports.ps1 in Windows (Admin)"
echo "  4. Firebase Console → Auth → Authorized domains → add \$AISEC_DOMAIN"
echo "  5. bash scripts/prod-start.sh   (or: aisec-prod)"
echo ""
