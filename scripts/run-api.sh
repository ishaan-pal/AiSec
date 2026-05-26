#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck source=scripts/cuda-libpath.sh
source "$ROOT/scripts/cuda-libpath.sh"
cuda_libpath "$ROOT"

if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

RELOAD_ARGS=()
if [[ "${AISEC_UVICORN_RELOAD:-0}" == "1" ]]; then
  RELOAD_ARGS=(--reload --reload-delay 2)
fi

exec "$ROOT/.venv/bin/uvicorn" backend.main:app \
  "${RELOAD_ARGS[@]}" \
  --host 127.0.0.1 \
  --port 8000
