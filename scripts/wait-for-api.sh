#!/usr/bin/env bash
# Block until the API health endpoint responds (used before starting Vite).
set -euo pipefail

URL="${AISEC_API_HEALTH_URL:-http://127.0.0.1:8000/api/v1/health/live}"
MAX_WAIT="${AISEC_API_WAIT_SECS:-90}"

echo "[wait-for-api] Waiting for ${URL} ..."
for ((i = 1; i <= MAX_WAIT; i++)); do
  if curl -sf "$URL" >/dev/null 2>&1; then
    echo "[wait-for-api] API ready (${i}s)"
    exit 0
  fi
  sleep 1
done

echo "[wait-for-api] ERROR: API not ready after ${MAX_WAIT}s" >&2
exit 1
