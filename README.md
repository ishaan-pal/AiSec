# AI Security Platform (AISEc)

Adversarial ML evaluation and robustness benchmarking for image classification models. Upload a PyTorch model and config, run red-team attacks (FGSM, PGD), review vulnerability reports, then apply blue-team hardening—all backed by a GPU Celery worker and per-user job history via Firebase Auth.

---

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Repository layout](#repository-layout)
- [Quick start (local development)](#quick-start-local-development)
- [Deployment options](#deployment-options)
  - [Option A — Free public UI (Vercel + your PC)](#option-a--free-public-ui-vercel--your-pc-recommended)
  - [Option B — Self-hosted on this machine (Caddy)](#option-b--self-hosted-on-this-machine-caddy)
  - [Option C — Docker (API + worker)](#option-c--docker-api--worker)
- [After every reboot (Vercel setup)](#after-every-reboot-vercel-setup)
- [Environment variables](#environment-variables)
- [Firebase authentication](#firebase-authentication)
- [API reference](#api-reference)
- [Supported stack](#supported-stack)
- [Makefile & scripts](#makefile--scripts)
- [Troubleshooting](#troubleshooting)
- [Further documentation](#further-documentation)

---

## Features

| Area | Capabilities |
|------|----------------|
| **Upload** | Custom model (`.pth`), YAML config, optional dataset |
| **Red team** | FGSM, PGD adversarial attacks with robustness metrics |
| **Blue team** | Adversarial training defense; download hardened checkpoints |
| **Jobs** | Async GPU queue (Celery), live progress, persisted history |
| **Auth** | Firebase (Google + email); per-user uploads and job isolation |
| **UI** | React + Vite stepper workflow, job sidebar, report modals |

---

## Architecture

```mermaid
flowchart LR
  subgraph client [Browser]
    UI[React UI]
  end
  subgraph host [Your machine]
    API[FastAPI :8000]
    Redis[(Redis)]
    Worker[Celery GPU worker]
    API --> Redis
    Worker --> Redis
    Worker --> GPU[NVIDIA GPU]
  end
  UI -->|HTTPS optional tunnel| API
```

**Components**

| Service | Role | Default |
|---------|------|---------|
| **Frontend** | Vite dev server or static build | `http://localhost:3000` |
| **API** | FastAPI, auth, job orchestration | `http://127.0.0.1:8000` |
| **Redis** | Celery broker and results | `redis://127.0.0.1:6379/0` |
| **Worker** | PyTorch + ART on GPU queue `gpu` | 1 concurrent task |
| **Database** | SQLite (default) or PostgreSQL | `./data/aisec.db` |

Heavy inference never runs on Vercel/Netlify—only on your machine (or Docker with NVIDIA runtime).

---

## Requirements

### Backend (WSL2 / Linux recommended)

- **Python** 3.12+ ([uv](https://github.com/astral-sh/uv) recommended)
- **Redis** (`sudo apt install redis-server`) or Docker
- **NVIDIA GPU** + CUDA 12.x drivers (for evaluation/defense jobs)
- **Firebase** service account JSON (production / multi-user)

### Frontend

- **Node.js** 20.19+ or 22.x ([nvm](https://github.com/nvm-sh/nvm) — see `frontend/.nvmrc`)

### Optional

- **Docker** + [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)
- **Caddy** (self-hosted HTTPS)
- **cloudflared** (free tunnel to expose local API)

---

## Repository layout

```
ai-red-team/
├── backend/           # FastAPI, Celery tasks, ART attacks, DB
├── frontend/          # React + Vite UI
├── scripts/           # Dev, prod, tunnel, CUDA helpers
├── deploy/            # Caddy, systemd, hosts snippet
├── docs/              # Detailed guides
├── bin/               # aisec, aisec-backend, aisec-prod wrappers
├── config.yaml        # Default model/dataset/attack settings
├── Procfile           # Honcho: dev (redis, worker, api, vite)
├── Procfile.backend   # Honcho: API + worker only (Vercel mode)
├── Procfile.prod      # Honcho: API + worker + Caddy
└── docker-compose.yml
```

**Never commit:** `.env`, `secrets/`, `.venv/`, `uploads/`, `reports/`, `trained_models/`, `frontend/dist/`.

---

## Quick start (local development)

### 1. Clone and install

```bash
git clone https://github.com/ishaan-pal/Aizen.git
cd Aizen   # or your clone directory name

uv sync
cd frontend && npm ci && cd ..
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — Firebase paths (see docs/FIREBASE_SETUP.md)

# Create frontend/.env.local — see docs/FIREBASE_SETUP.md
# Add VITE_FIREBASE_* keys from Firebase Console
```

Create `secrets/firebase-service-account.json` and set in `.env`:

```env
AISEC_FIREBASE_PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/secrets/firebase-service-account.json
```

### 3. Run everything (one terminal)

```bash
make dev
# or: bash scripts/aisec.sh
# or: ~/ai-red-team/bin/aisec   (add bin/ to PATH or use alias)
```

Open **http://localhost:3000** (UI) · API docs at **http://127.0.0.1:8000/docs**

Stop stale processes:

```bash
make dev-stop
```

Check status:

```bash
bash scripts/dev-status.sh
```

---

## Deployment options

### Option A — Free public UI (Vercel + your PC) **(recommended)**

| Part | Where |
|------|--------|
| React UI | [Vercel](https://vercel.com) (`*.vercel.app`) |
| API + GPU | Your machine |
| Public API URL | [Cloudflare quick tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) |

**One-time setup**

1. Push repo to GitHub.
2. Vercel → Import repo → **Root Directory:** `frontend`.
3. Set environment variables (see `frontend/.env.vercel.example`):
   - `VITE_API_BASE` = `https://YOUR-TUNNEL.trycloudflare.com/api/v1`
   - All `VITE_FIREBASE_*` from `frontend/.env.local`
4. Firebase → **Authorized domains** → add your `*.vercel.app` hostname.
5. In root `.env`, set `AISEC_CORS_ORIGINS` to include Vercel + tunnel origins (no trailing slashes).

Full guide: **[docs/FREE_HOSTING.md](docs/FREE_HOSTING.md)**

---

### Option B — Self-hosted on this machine (Caddy)

Serve built UI + API on HTTPS (e.g. `aizen.dev` via `/etc/hosts` or a real domain).

```bash
bash scripts/prod-install.sh   # Caddy + frontend build
# Configure AISEC_DOMAIN in .env — see deploy/production.env.example
make prod                      # or: aisec-prod
```

Guide: **[docs/PRODUCTION_SELF_HOST.md](docs/PRODUCTION_SELF_HOST.md)**

---

### Option C — Docker (API + worker)

```bash
cp .env.example .env
docker compose build
docker compose up -d
```

- API: http://localhost:8000  
- Flower (optional): http://localhost:5555  

GPU worker requires NVIDIA Container Toolkit. Guide: **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**

---

## After every reboot (Vercel setup)

Quick tunnels get a **new URL each time** you start `tunnel-api.sh`. Follow this every time you restart your PC.

| Step | Terminal | Command |
|------|----------|---------|
| 1 | **A** | `cd ~/ai-red-team && bash scripts/backend-only.sh` |
| 2 | **B** | `cd ~/ai-red-team && bash scripts/tunnel-api.sh` |
| 3 | — | Copy `https://….trycloudflare.com` from tunnel logs |
| 4 | Vercel | Update `VITE_API_BASE` → `https://….trycloudflare.com/api/v1` |
| 5 | Vercel | **Redeploy** |
| 6 | Browser | Open your Vercel URL (Ctrl+Shift+R) |

**Sanity checks**

```bash
# Local API
curl -s http://127.0.0.1:8000/api/v1/health/live

# Through tunnel (replace host)
curl -s https://YOUR-TUNNEL.trycloudflare.com/api/v1/health/live
```

If the UI shows **Offline**, the tunnel URL in Vercel does not match the running tunnel, or CORS is missing your Vercel origin in `AISEC_CORS_ORIGINS`.

---

## Environment variables

### Root `.env` (backend)

| Variable | Description |
|----------|-------------|
| `REDIS_URL` | Celery broker (default `redis://127.0.0.1:6379/0`) |
| `AISEC_FIREBASE_PROJECT_ID` | Firebase project ID |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account JSON |
| `AISEC_CORS_ORIGINS` | Comma-separated allowed browser origins (no trailing `/`) |
| `AISEC_UVICORN_RELOAD` | `1` for dev hot-reload (can be unstable on WSL) |
| `AISEC_UVICORN_WORKERS` | API workers in production (default `2`) |
| `AISEC_DOMAIN` | Hostname for Caddy self-host mode |
| `AISEC_TLS_INTERNAL` | `1` = Caddy local CA (no Let's Encrypt) |

See `.env.example` and `deploy/production.env.example`.

### `frontend/.env.local` (Vite)

| Variable | Description |
|----------|-------------|
| `VITE_FIREBASE_*` | Firebase web SDK config |
| `VITE_API_BASE` | `/api/v1` for local dev (proxied to API) |

For Vercel builds, set the same Firebase keys plus absolute `VITE_API_BASE` pointing at your tunnel.

---

## Firebase authentication

1. Create a Firebase project → enable **Email/Password** and **Google**.
2. **Frontend:** copy web config to `frontend/.env.local`.
3. **Backend:** download service account JSON → `secrets/` → set `GOOGLE_APPLICATION_CREDENTIALS`.
4. **Authorized domains:** `localhost`, your Vercel hostname, etc.

Without Firebase, local dev can run with auth disabled (not for production).

Details: **[docs/FIREBASE_SETUP.md](docs/FIREBASE_SETUP.md)**

---

## API reference

Base path: `/api/v1` · Interactive docs: `/docs`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health/live` | Fast liveness (no GPU probe) |
| GET | `/health` | Full health + registry + PyTorch version |
| GET | `/stats` | Platform job/upload counts (auth) |
| POST | `/upload/model` | Upload model file |
| POST | `/upload/config` | Upload YAML config |
| POST | `/upload/dataset` | Upload dataset archive |
| GET | `/upload` | List your uploads |
| POST | `/evaluate` | Queue evaluation job |
| POST | `/defend` | Queue defense job |
| GET | `/job/{id}` | Job status and progress |
| GET | `/report/{id}` | Evaluation report JSON |
| GET | `/jobs` | List jobs |
| GET | `/attacks` | Registered attack plugins |
| GET | `/defenses` | Registered defense plugins |
| GET | `/download/model/{id}` | Download hardened model |

Authenticated requests require header: `Authorization: Bearer <Firebase ID token>`.

---

## Supported stack

| Category | Options |
|----------|---------|
| **Models** | resnet18/34/50, mobilenet_v2, efficientnet_b0 (+ custom `.pth`) |
| **Datasets** | cifar10, cifar100, mnist, image folder uploads |
| **Attacks** | `fgsm`, `pgd` |
| **Defenses** | `adversarial_training` |
| **Framework** | PyTorch via [ART](https://github.com/Trusted-AI/adversarial-robustness-toolbox) |

Defaults live in `config.yaml`.

---

## Makefile & scripts

| Command | Purpose |
|---------|---------|
| `make dev` / `aisec` | Redis + worker + API + Vite (port 3000) |
| `make dev-stop` | Kill stale dev processes |
| `make backend` | API + worker only (for Vercel) |
| `make tunnel` | Cloudflare quick tunnel → port 8000 |
| `make prod` | Self-hosted Caddy + API + worker |
| `make prod-build` | Build `frontend/dist` |
| `make docker-up` | Start Docker stack |
| `bash scripts/dev-status.sh` | Check ports 3000 / 8000 |

**Wrappers:** `bin/aisec`, `bin/aisec-backend`, `bin/aisec-prod`

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| **UI shows Offline** | Tunnel URL changed → update Vercel `VITE_API_BASE` and redeploy; ensure `backend-only` + `tunnel-api` are running |
| **CORS error in browser** | Add exact origins to `AISEC_CORS_ORIGINS` (no trailing slash); restart backend |
| **Firebase `unauthorized-domain`** | Add hostname in Firebase Console → Authorized domains |
| **Port 3000 / 8000 in use** | `make dev-stop` or `bash scripts/prod-stop.sh` |
| **Worker / CUDA errors** | Run `bash scripts/ensure-cuda-libs.sh`; see WSL GPU docs |
| **Vite won’t start** | Use Node 22: `nvm use` in `frontend/` |
| **Health hangs** | Use `/api/v1/health/live`; avoid enabling API reload on WSL with GPU worker |

---

## Further documentation

| Document | Topic |
|----------|--------|
| [docs/FREE_HOSTING.md](docs/FREE_HOSTING.md) | Vercel + Cloudflare tunnel |
| [docs/PRODUCTION_SELF_HOST.md](docs/PRODUCTION_SELF_HOST.md) | Caddy on your machine |
| [docs/FIREBASE_SETUP.md](docs/FIREBASE_SETUP.md) | Auth configuration |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Docker / cloud GPU hosts |
| [docs/SCALING.md](docs/SCALING.md) | Postgres, horizontal scaling |

---

## License

See repository license file if present. Third-party: PyTorch, ART, Firebase, FastAPI, Celery.

---

**Summary:** Develop locally with `make dev`. Ship the UI to Vercel for free; keep the GPU backend on your PC and expose it with `make tunnel`. After each reboot, restart backend + tunnel and sync the new tunnel URL in Vercel.
