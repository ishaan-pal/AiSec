#!/usr/bin/env bash
# Run Redis + Celery GPU worker + API on this machine (for free UI on Vercel/Netlify).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash "$ROOT/scripts/ensure-cuda-libs.sh"
# shellcheck source=scripts/cuda-libpath.sh
source "$ROOT/scripts/cuda-libpath.sh"
cuda_libpath "$ROOT"

bash "$ROOT/scripts/prod-stop.sh"
bash "$ROOT/scripts/dev-stop.sh"

echo ""
echo "Backend only (API http://127.0.0.1:8000) — UI: deploy frontend to Vercel/Netlify"
echo "Expose API: bash scripts/tunnel-api.sh"
echo ""

exec uv run honcho start -f Procfile.backend
