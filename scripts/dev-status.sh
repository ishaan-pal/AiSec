#!/usr/bin/env bash
# Quick check: are API + frontend reachable from this machine?
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
API_LIVE="${AISEC_API_HEALTH_URL:-http://127.0.0.1:8000/api/v1/health/live}"
UI_URL="${AISEC_UI_URL:-http://127.0.0.1:3000/}"

echo "=== AI Security dev status ==="
echo ""

echo "Listening ports:"
ss -tlnp 2>/dev/null | grep -E ':3000|:8000|:6379' || echo "  (none on 3000/8000/6379)"
echo ""

echo "Processes:"
pgrep -af "honcho|uvicorn|vite" 2>/dev/null | head -8 || echo "  (no honcho/uvicorn/vite)"
echo ""

echo "API  ${API_LIVE}"
if curl -sf --max-time 3 "$API_LIVE" 2>/dev/null; then
  echo ""
else
  echo "  FAIL — start stack: aisec"
fi
echo ""

echo "UI   ${UI_URL}"
code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 3 "$UI_URL" 2>/dev/null || echo "000")
if [[ "$code" == "200" ]]; then
  echo "  OK (HTTP $code)"
else
  echo "  FAIL (HTTP $code) — wait for Vite or run: aisec"
fi
echo ""

if grep -qi microsoft /proc/version 2>/dev/null; then
  wsl_ip=$(hostname -I 2>/dev/null | awk '{print $1}')
  echo "WSL2 — open in your Windows browser:"
  echo "  http://127.0.0.1:3000/"
  if [[ -n "${wsl_ip:-}" ]]; then
    echo "  http://${wsl_ip}:3000/   (if localhost does not connect)"
  fi
  echo ""
  echo "From WSL you can launch the browser: explorer.exe http://127.0.0.1:3000/"
fi

echo ""
echo "Correct ports: UI :3000 | API :8000 (not 8001)"
