#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

if [[ -z "${AISEC_DOMAIN:-}" ]]; then
  echo "ERROR: Set AISEC_DOMAIN in .env before production start." >&2
  echo "Copy from: deploy/production.env.example" >&2
  exit 1
fi

bash "$ROOT/scripts/ensure-cuda-libs.sh"
# shellcheck source=scripts/cuda-libpath.sh
source "$ROOT/scripts/cuda-libpath.sh"
cuda_libpath "$ROOT"

bash "$ROOT/scripts/prod-stop.sh"
bash "$ROOT/scripts/dev-stop.sh"

if [[ ! -f "$ROOT/frontend/dist/index.html" ]]; then
  bash "$ROOT/scripts/prod-build-frontend.sh"
fi

echo ""
echo "Starting production stack for https://${AISEC_DOMAIN}/"
if [[ "${AISEC_TLS_INTERNAL:-1}" == "1" ]]; then
  echo "  (internal TLS — add deploy/hosts-snippet.txt to /etc/hosts if needed)"
fi
echo "  API (internal): http://127.0.0.1:8000"
echo "  Dev UI :3000 is NOT started in production mode."
echo ""

exec uv run honcho start -f Procfile.prod
