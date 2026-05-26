# AI Security Platform

Adversarial ML evaluation and robustness benchmarking platform.

## Quick Start

### Option A — Docker (recommended)

    docker-compose up -d

Platform available at:
- API      : http://localhost:8000
- Docs     : http://localhost:8000/docs
- Flower   : http://localhost:5555

### Option B — Local development

    Terminal 1: make dev-redis
    Terminal 2: make dev-worker
    Terminal 3: make dev-api
    Terminal 4: make dev-flower (optional)

## API Endpoints

| Method | Endpoint              | Description               |
|--------|-----------------------|---------------------------|
| GET    | /api/v1/health        | Platform health + GPU info|
| POST   | /api/v1/evaluate      | Submit evaluation job     |
| POST   | /api/v1/defend        | Submit defense job        |
| GET    | /api/v1/job/{id}      | Poll job status           |
| GET    | /api/v1/report/{id}   | Fetch report              |
| GET    | /api/v1/reports       | List all reports          |
| GET    | /api/v1/attacks       | List registered attacks   |
| GET    | /api/v1/defenses      | List registered defenses  |

## Supported

| Category   | Options                                              |
|------------|------------------------------------------------------|
| Models     | resnet18, resnet34, resnet50, mobilenet_v2, efficientnet_b0 |
| Datasets   | cifar10, cifar100, mnist                             |
| Attacks    | fgsm, pgd                                            |
| Defenses   | adversarial_training                                 |
| Frameworks | pytorch                                              |

## Architecture

    FastAPI (API layer)
        |
    Redis Queue (job broker)
        |
    Celery Worker (GPU execution)
        |
    ART (adversarial attacks + defenses)
        |
    PyTorch (model inference)
