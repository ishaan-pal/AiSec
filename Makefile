.PHONY: dev dev-stop aisec backend tunnel prod prod-install prod-build prod-stop prod-status docker-up docker-down docker-build logs train

# ── Local development (single terminal) ─────────────────────────
aisec:
	bash scripts/aisec.sh

dev-stop:
	bash scripts/dev-stop.sh

dev:
	bash scripts/aisec.sh

# ── Free hosting: backend here + UI on Vercel/Netlify ───────────
backend:
	bash scripts/backend-only.sh

tunnel:
	bash scripts/tunnel-api.sh

# ── Production (this machine + custom domain) ───────────────────
prod-install:
	bash scripts/prod-install.sh

prod-build:
	bash scripts/prod-build-frontend.sh

prod:
	bash scripts/prod-start.sh

prod-stop:
	bash scripts/prod-stop.sh

prod-status:
	@echo "Domain: $${AISEC_DOMAIN:-not set in .env}"
	@curl -sf --max-time 3 "https://$${AISEC_DOMAIN}/api/v1/health/live" 2>/dev/null || echo "HTTPS health check failed (set AISEC_DOMAIN and ensure prod is running)"

# ── Local development (split terminals) ────────────────────────
dev-redis:
	bash scripts/ensure-redis.sh

dev-worker:
	bash scripts/run-worker.sh

dev-api:
	bash scripts/run-api.sh

dev-flower:
	uv run celery -A backend.core.celery_app flower --port=5555

train:
	uv run python -m backend.core.trainer

# ── Docker ────────────────────────────────────────────────────
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-logs-api:
	docker-compose logs -f api

docker-logs-worker:
	docker-compose logs -f worker

docker-shell-api:
	docker exec -it aisec_api bash

docker-shell-worker:
	docker exec -it aisec_worker bash

# ── Health check ──────────────────────────────────────────────
health:
	curl -s http://localhost:8000/api/v1/health | python3 -m json.tool

dev-frontend:
	cd frontend && npm run dev
