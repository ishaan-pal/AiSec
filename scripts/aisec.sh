#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash "$ROOT/scripts/ensure-cuda-libs.sh"

# shellcheck source=scripts/cuda-libpath.sh
source "$ROOT/scripts/cuda-libpath.sh"
cuda_libpath "$ROOT"

bash "$ROOT/scripts/dev-stop.sh"

echo ""
echo "Starting AI Security Platform (UI :3000, API :8000)..."
if grep -qi microsoft /proc/version 2>/dev/null; then
  echo "WSL: use http://127.0.0.1:3000/ in your Windows browser (not port 8001)."
fi
echo ""

exec uv run honcho start -f Procfile
