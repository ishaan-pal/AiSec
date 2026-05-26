# Cloud deployment (GPU)

Deploy the platform on any Linux host with Docker, NVIDIA drivers, and a GPU (RunPod, Lambda Labs, AWS EC2 `g4dn`, etc.).

## Prerequisites

- Docker 24+ with [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)
- Open ports: `8000` (API), `6379` (Redis, internal), optional `5555` (Flower)

## Quick start

```bash
git clone <your-repo> && cd ai-red-team
cp .env.example .env
# Set a production API key:
echo 'AISEC_AUTH__API_KEY='$(openssl rand -hex 32) >> .env

docker compose build
docker compose up -d
```

- API: `http://<host>:8000/docs`
- Health: `http://<host>:8000/api/v1/health`
- All clients must send header: `X-API-Key: <your-key>` (except `/api/v1/health`)

## Persistent data

Mount these volumes (already in `docker-compose.yml`):

| Path | Purpose |
|------|---------|
| `./uploads` | User models, datasets, configs |
| `./reports` | Evaluation & defense JSON |
| `./trained_models` | Hardened `.pth` checkpoints |
| `./data` | SQLite job/upload index (`data/aisec.db`) |

Add to `docker-compose.yml` under `api` and `worker`:

```yaml
- ./data:/app/data
```

## RunPod / Lambda Labs

1. Pick a PyTorch + CUDA template (Ubuntu 22.04, CUDA 12.x).
2. Clone repo, install Docker if missing.
3. Expose port `8000` in the pod/network settings.
4. Run `docker compose up -d`.
5. Point your browser at the public IP; set `VITE_API_KEY` if you build a static frontend.

For **frontend in production**, build and serve behind nginx or use the API only:

```bash
cd frontend && npm run build
# Serve dist/ with any static host; set VITE_API_BASE to your public API URL at build time.
```

## AWS EC2 (g4dn.xlarge example)

1. AMI: Deep Learning AMI or Ubuntu + NVIDIA drivers.
2. Security group: inbound TCP 8000 from your IP.
3. Same `docker compose` flow as above.
4. Optional: TLS termination with Caddy/nginx in front of port 8000.

## Environment variables

| Variable | Description |
|----------|-------------|
| `REDIS_URL` | Celery broker (default `redis://redis:6379/0` in Compose) |
| `AISEC_AUTH__API_KEY` | Enables API key auth when set |
| `AISEC_DEVICE__DEVICE` | `auto`, `cuda`, or `cpu` (worker should use `auto`) |
| `AISEC_PLATFORM__CORS_ORIGINS` | JSON list of allowed frontend origins |

## Downloads after defense

```http
GET /api/v1/download/model/{job_id}
Header: X-API-Key: ...
```

Returns the hardened `.pth` file when the defense job completed.

## Scaling

- **API**: horizontal scale behind a load balancer (stateless).
- **Worker**: one GPU worker per GPU; increase `concurrency` only if VRAM allows.
- **Redis**: use managed Redis (ElastiCache, Upstash) by setting `REDIS_URL`.

## Local dev (single terminal)

```bash
bash scripts/aisec.sh
# or: make aisec
```

Open http://localhost:3000
