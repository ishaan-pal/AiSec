#!/usr/bin/env bash
# Free public HTTPS URL to your local API (no domain purchase, no router port-forward).
# Requires cloudflared: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_URL="${AISEC_TUNNEL_TARGET:-http://127.0.0.1:8000}"

if ! curl -sf --max-time 2 "${API_URL}/api/v1/health/live" >/dev/null 2>&1; then
  echo "[tunnel] ERROR: API not reachable at ${API_URL}" >&2
  echo "[tunnel] Start backend first: bash scripts/backend-only.sh" >&2
  exit 1
fi

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "[tunnel] Install cloudflared:"
  echo "  https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"
  echo "  Or: sudo apt install cloudflared  (after adding Cloudflare apt repo)"
  exit 1
fi

echo "[tunnel] Starting free HTTPS tunnel → ${API_URL}"
echo "[tunnel] Copy the https://….trycloudflare.com URL from the log below."
echo ""
echo "  Vercel → VITE_API_BASE=<that-url>/api/v1"
echo "  .env   → add https://….trycloudflare.com to AISEC_CORS_ORIGINS"
echo "  Firebase → add your *.vercel.app site to Authorized domains"
echo ""

exec cloudflared tunnel --url "$API_URL"
