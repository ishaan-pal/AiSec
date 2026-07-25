#!/usr/bin/env bash
# Expose NVIDIA wheels shipped inside the project venv (cuDNN, NCCL, etc.).
# PyTorch pip builds expect these on LD_LIBRARY_PATH at runtime.

cuda_libpath() {
  local root="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
  local site="${root}/.venv/lib/python3.12/site-packages/nvidia"
  if [[ ! -d "$site" ]]; then
    return 0
  fi
  local paths=()
  local libdir
  while IFS= read -r -d '' libdir; do
    paths+=("$libdir")
  done < <(find "$site" -type d -name lib -print0 2>/dev/null)
  if ((${#paths[@]} == 0)); then
    return 0
  fi
  local joined
  joined=$(IFS=:; echo "${paths[*]}")
  if [[ -n "${LD_LIBRARY_PATH:-}" ]]; then
    export LD_LIBRARY_PATH="${joined}:${LD_LIBRARY_PATH}"
  else
    export LD_LIBRARY_PATH="${joined}"
  fi
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  cuda_libpath
  echo "LD_LIBRARY_PATH=${LD_LIBRARY_PATH}"
fi
