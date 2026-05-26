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

exec "$ROOT/.venv/bin/celery" -A backend.core.celery_app worker \
  --loglevel=info \
  --queues=gpu \
  --concurrency=1
