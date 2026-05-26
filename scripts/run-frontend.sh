#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

bash "$ROOT/scripts/wait-for-api.sh"
cd "$ROOT/frontend"

if grep -qi microsoft /proc/version 2>/dev/null; then
  wsl_ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  echo "[frontend] Open in browser: http://127.0.0.1:3000/"
  if [[ -n "${wsl_ip:-}" ]]; then
    echo "[frontend] If that fails from Windows, try: http://${wsl_ip}:3000/"
  fi
fi

NODE_VER="$(tr -d '[:space:]' < "$ROOT/frontend/.nvmrc" 2>/dev/null || echo 22)"
NVM_NODE="${NVM_DIR:-$HOME/.nvm}/versions/node/v${NODE_VER}/bin"
if [[ -d "$NVM_NODE" ]]; then
  export PATH="${NVM_NODE}:${PATH}"
fi

exec npm run dev
