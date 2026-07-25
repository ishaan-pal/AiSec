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
  echo "[caddy] ERROR: Set AISEC_DOMAIN in .env (see deploy/production.env.example)" >&2
  exit 1
fi

if [[ ! -d "$ROOT/frontend/dist" ]] || [[ ! -f "$ROOT/frontend/dist/index.html" ]]; then
  echo "[caddy] ERROR: frontend/dist missing. Run: bash scripts/prod-build-frontend.sh" >&2
  exit 1
fi

if ! command -v caddy >/dev/null 2>&1; then
  echo "[caddy] ERROR: caddy not installed. Run: bash scripts/prod-install.sh" >&2
  exit 1
fi

export AISEC_ROOT="$ROOT"
export AISEC_DOMAIN_WWW="${AISEC_DOMAIN_WWW:-www.${AISEC_DOMAIN}}"

TLS_LINE=""
if [[ "${AISEC_TLS_INTERNAL:-1}" == "1" ]]; then
  TLS_LINE="tls internal"
  echo "[caddy] Using internal TLS (trust Caddy CA or use deploy/hosts-snippet.txt)"
else
  echo "[caddy] Using automatic HTTPS (Let's Encrypt) — DNS must point to this server"
fi
export TLS_LINE

GEN="$ROOT/deploy/Caddyfile.generated"
envsubst '${AISEC_DOMAIN} ${AISEC_DOMAIN_WWW} ${AISEC_ROOT} ${TLS_LINE}' \
  < "$ROOT/deploy/Caddyfile.in" > "$GEN"

run_caddy() {
  exec caddy run --config "$GEN" --adapter caddyfile
}

if [[ "${AISEC_CADDY_USE_SUDO:-1}" == "1" ]] && [[ "$(id -u)" -ne 0 ]]; then
  echo "[caddy] Starting https://${AISEC_DOMAIN}/ (sudo for ports 80/443)"
  exec sudo -E env \
    AISEC_ROOT="$AISEC_ROOT" \
    AISEC_DOMAIN="$AISEC_DOMAIN" \
    AISEC_DOMAIN_WWW="$AISEC_DOMAIN_WWW" \
    TLS_LINE="$TLS_LINE" \
    bash -c "envsubst '\${AISEC_DOMAIN} \${AISEC_DOMAIN_WWW} \${AISEC_ROOT} \${TLS_LINE}' < '$ROOT/deploy/Caddyfile.in' > '$GEN' && exec caddy run --config '$GEN' --adapter caddyfile"
fi

run_caddy
