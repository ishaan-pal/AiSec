# Self-hosted production (your machine as the server)

Run the same native stack as local dev (GPU worker on this box, SQLite/Postgres, Firebase auth). **Caddy** terminates HTTPS on your **custom domain** and serves the built React app; the API stays on `127.0.0.1:8000` behind the proxy.

This is **not** cloud hosting — your PC/WSL remains the server.

## What I need from you

| Item | You provide |
|------|-------------|
| **Domain name** | **`aizen.dev`** (configured in `.env`; add `deploy/hosts-snippet.txt` to `/etc/hosts` on this machine) |
| **DNS** | `A` record pointing that hostname to your **public** IP (check [whatismyip.com](https://www.whatismyip.com)) |
| **Router** | Port forward **TCP 80 and 443** to this PC’s LAN IP |
| **WSL2 only** | Run `deploy/wsl-forward-ports.ps1` in **Windows PowerShell (Admin)** so 80/443 reach Linux |
| **Firebase** | [Console](https://console.firebase.google.com) → Authentication → Settings → **Authorized domains** → add your domain |
| **`.env`** | `AISEC_DOMAIN` and `AISEC_CORS_ORIGINS=https://…` (see `deploy/production.env.example`) |

Optional: static public IP or Dynamic DNS (No-IP, DuckDNS) if your ISP changes your IP.

## One-time setup

```bash
cd ~/ai-red-team

# 1. Merge production vars into .env
cat deploy/production.env.example   # edit AISEC_DOMAIN and CORS to match your hostname

# 2. Install Caddy + build frontend
bash scripts/prod-install.sh

# 3. WSL: forward ports on Windows (Admin PowerShell)
#    .\deploy\wsl-forward-ports.ps1
```

## Start / stop

```bash
# Production (HTTPS on your domain, no Vite :3000)
aisec-prod
# or: bash scripts/prod-start.sh

# Stop
bash scripts/prod-stop.sh

# Dev (localhost:3000) — unchanged
aisec
```

After start, open **`https://YOUR_DOMAIN/`** (not port 3000 or 8001).

## Architecture

```text
Internet → router :443 → (Windows → WSL) → Caddy :443
              ├─ /        → frontend/dist (static)
              └─ /api/*   → uvicorn 127.0.0.1:8000
Redis + Celery GPU worker run locally (same as dev).
```

## Environment variables

| Variable | Purpose |
|----------|---------|
| `AISEC_DOMAIN` | Hostname for TLS certificate (required) |
| `AISEC_CORS_ORIGINS` | `https://your-domain` (comma-separated) |
| `AISEC_UVICORN_WORKERS` | API workers (default `2`) |
| `AISEC_CADDY_USE_SUDO` | `1` = sudo for ports 80/443 (default) |

Firebase backend keys stay in root `.env`; web keys in `frontend/.env.local` (copied to `.env.production.local` on build).

## Rebuild UI after frontend changes

```bash
bash scripts/prod-build-frontend.sh
bash scripts/prod-stop.sh && aisec-prod
```

## Auto-start on boot (optional)

See `deploy/systemd/aisec.service`. WSL2 needs `systemd=true` in `/etc/wsl.conf` and a Windows restart of WSL.

## Troubleshooting

```bash
bash scripts/dev-status.sh          # dev ports only
curl -s https://YOUR_DOMAIN/api/v1/health/live
sudo journalctl -u caddy -n 50      # if using system caddy package
```

- **Certificate fails**: ports 80/443 must reach this machine from the internet (router + WSL forward).
- **Sign-in fails**: add domain in Firebase Authorized domains; use HTTPS only.
- **502 on /api**: API not running — check `aisec-prod` logs for `api.1`.

## Dev vs production

| | Dev (`aisec`) | Production (`aisec-prod`) |
|--|---------------|---------------------------|
| UI | Vite `:3000` | Static files via Caddy HTTPS |
| API | `:8000` (local) | `:8000` internal, public `/api` |
| URL | http://127.0.0.1:3000 | https://your-domain |
