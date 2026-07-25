#!/usr/bin/env bash
# Re-download NVIDIA wheel binaries if lib/ folders are empty (broken partial install).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SITE="${ROOT}/.venv/lib/python3.12/site-packages/nvidia"

need_reinstall() {
  local pkg="$1"
  local libdir="${SITE}/${pkg}/lib"
  if [[ ! -d "$libdir" ]]; then
    return 0
  fi
  compgen -G "${libdir}/*.so*" >/dev/null || return 0
  return 1
}

missing=()
for pkg in cudnn nccl cublas cuda_runtime; do
  if need_reinstall "$pkg"; then
    missing+=("$pkg")
  fi
done

if ((${#missing[@]} == 0)); then
  exit 0
fi

echo "[ensure-cuda-libs] Missing .so files under nvidia/{${missing[*]}} — reinstalling CUDA wheels..."
cd "$ROOT"
uv pip install --force-reinstall \
  nvidia-cublas-cu12 nvidia-cuda-cupti-cu12 nvidia-cuda-nvrtc-cu12 nvidia-cuda-runtime-cu12 \
  nvidia-cudnn-cu12 nvidia-cufft-cu12 nvidia-curand-cu12 nvidia-cusolver-cu12 \
  nvidia-cusparse-cu12 nvidia-nccl-cu12 nvidia-nvtx-cu12
