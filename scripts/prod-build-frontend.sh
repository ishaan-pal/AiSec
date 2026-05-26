#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"

NODE_VER="$(tr -d '[:space:]' < "$ROOT/frontend/.nvmrc" 2>/dev/null || echo 22)"
NVM_NODE="${NVM_DIR:-$HOME/.nvm}/versions/node/v${NODE_VER}/bin"
if [[ -d "$NVM_NODE" ]]; then
  export PATH="${NVM_NODE}:${PATH}"
fi

if [[ ! -f "$ROOT/frontend/.env.local" ]]; then
  echo "[prod-build] ERROR: Missing frontend/.env.local (Firebase web config)" >&2
  exit 1
fi

# Vite loads .env.production.local for `vite build` (same Firebase keys as dev)
if [[ ! -f "$ROOT/frontend/.env.production.local" ]]; then
  echo "[prod-build] Creating frontend/.env.production.local from .env.local"
  cp "$ROOT/frontend/.env.local" "$ROOT/frontend/.env.production.local"
fi

echo "[prod-build] Building static UI (API calls go to /api/v1 on same host)..."
npm run build
echo "[prod-build] Done → frontend/dist/"
