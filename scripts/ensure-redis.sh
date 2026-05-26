#!/usr/bin/env bash
# Wait for Redis on 127.0.0.1:6379; start native redis-server if needed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

redis_up() {
  redis-cli -h 127.0.0.1 -p 6379 ping 2>/dev/null | grep -q PONG
}

if redis_up; then
  exec sleep infinity
fi

if command -v redis-server >/dev/null 2>&1; then
  echo "[redis] Starting local redis-server on 127.0.0.1:6379"
  redis-server --daemonize yes --bind 127.0.0.1 --port 6379
elif command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[redis] Starting Redis via docker compose"
  docker compose -f "$ROOT/docker-compose.yml" up -d redis
else
  echo "[redis] ERROR: Redis is not running and could not be started." >&2
  echo "[redis] Install: sudo apt install redis-server   (WSL/Linux)" >&2
  echo "[redis] Or enable Docker Desktop WSL integration." >&2
  exit 1
fi

for _ in $(seq 1 30); do
  if redis_up; then
    echo "[redis] Ready (PONG)"
    exec sleep infinity
  fi
  sleep 1
done

echo "[redis] ERROR: Redis did not become ready in 30s" >&2
exit 1
