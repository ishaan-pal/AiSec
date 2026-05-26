#!/usr/bin/env bash
# Stop stale API / worker / frontend from previous aisec or honcho runs.
set -euo pipefail

echo "[dev-stop] Stopping stale dev processes..."

pkill -f "uvicorn backend.main:app" 2>/dev/null || true
pkill -f "celery -A backend.core.celery_app worker" 2>/dev/null || true
pkill -f "vite.*frontend" 2>/dev/null || true
pkill -f "node.*vite" 2>/dev/null || true

kill_port() {
  local port="$1"
  local pids=""
  if command -v fuser >/dev/null 2>&1; then
    pids="$(fuser -n tcp "$port" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' || true)"
  fi
  if [[ -z "$pids" ]] && command -v ss >/dev/null 2>&1; then
    pids="$(ss -tlnp 2>/dev/null | grep ":${port} " | sed -n 's/.*pid=\([0-9]*\).*/\1/p' | sort -u || true)"
  fi
  if [[ -n "$pids" ]]; then
    echo "[dev-stop] Freeing port ${port} (pids: ${pids//$'\n'/ })"
    # shellcheck disable=SC2086
    kill -TERM $pids 2>/dev/null || true
    sleep 1
    # shellcheck disable=SC2086
    kill -KILL $pids 2>/dev/null || true
  fi
}

for port in 8000 3000 3001; do
  kill_port "$port"
done

sleep 1
echo "[dev-stop] Done."
