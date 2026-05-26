# Scaling and configuration

## Configuration layers (no hardcoded production values)

| Layer | Purpose |
|--------|---------|
| `config.yaml` | Default ML pipeline, paths, attack params |
| `.env` / `AISEC_*` | Secrets, DB URL, Firebase, CORS, limits |
| `frontend/.env.local` | Firebase web client, API base URL |

Change behavior without code edits by updating env or YAML.

## Local vs production

| Concern | Local (`make dev` / `aisec`) | Production |
|---------|------------------------------|------------|
| Database | SQLite `data/aisec.db` | PostgreSQL via `AISEC_DATABASE_URL` |
| Auth | Optional (unset `AISEC_FIREBASE_PROJECT_ID`) | Required Firebase on API + frontend |
| API process | Single uvicorn + reload | Gunicorn; use **one worker** with SQLite, multiple with Postgres |
| Storage | `./uploads`, `./reports` on disk | Shared volume or object store (S3) — not built-in yet |
| Redis | `127.0.0.1:6379` | Managed Redis with TLS/auth |

## Multi-user isolation

When Firebase is enabled:

- Uploads and jobs are stored with `user_id`.
- List endpoints filter by signed-in user.
- Job status, reports, downloads, and evaluate/defend asset IDs are **ownership-checked** (`backend/core/access.py`).

## Future scaling (not implemented)

- Per-user storage prefixes or object storage
- Batch job status API (reduce frontend polling)
- Streaming uploads (avoid loading full file into RAM)
- Horizontal Celery workers with one GPU per worker process
