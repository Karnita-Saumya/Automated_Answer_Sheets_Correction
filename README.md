# Answer Evaluation Lab

Prototype for evaluating handwritten Hindi/English answer sheets: Gemini-based OCR,
side-by-side comparison of models and OpenCV preprocessing variants, rubric generation from
a question paper + model answer, and evidence-backed grading.

> Scope: up to 10 pages per demo. The architecture keeps scalable boundaries (independent
> page jobs, queues, storage abstraction), but the prototype does **not** demonstrate
> production-scale throughput.

## Status

| Phase | Status |
|---|---|
| 0 — Foundation (Docker, DB schema, jobs, storage, logging, UI shell) | ✅ Done |
| 1 — Ingestion + OpenCV preprocessing | Next |
| 2–7 — OCR lab, segmentation, rubric, grading, benchmarks, hardening | Planned |

See [PROGRESS.md](PROGRESS.md) for details and [ARCHITECTURE.md](ARCHITECTURE.md) for design.

## Technology stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic, Celery, Redis, PostgreSQL 16
- **Frontend:** React 19, TypeScript, Vite 6, Tailwind CSS v4, shadcn/ui components, Lucide icons
- **Infra:** Docker Compose; local file storage behind an interface (S3/GCS-ready)
- Later phases add OpenCV, Pillow, PyMuPDF and the official `google-genai` SDK.

## Prerequisites

- Docker Desktop (with Compose v2)
- Node 20+ and Python 3.12+ are only needed to run tools outside Docker.

## Quick start

```bash
cp .env.example .env          # add GEMINI_API_KEY later (Phase 2); never commit .env
docker compose up --build
```

| What | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API docs (OpenAPI) | http://localhost:8000/docs |
| Liveness / readiness | http://localhost:8000/health, http://localhost:8000/health/ready |

`docker compose up` starts **postgres**, **redis**, **api**, **worker** and **frontend**.
The `api` container applies database migrations (`alembic upgrade head`) before it starts;
the worker waits until the API is healthy.

The sidebar shows backend health (polled every 15 s). On **Overview**, *Run worker
round-trip test* enqueues a Celery task and shows its persisted job status.

## Common commands

```bash
# Backend tests (unit + integration against the answer_eval_test database)
docker compose exec api pytest

# Lint / format backend
docker compose exec api ruff check app tests alembic
docker compose exec api ruff format app tests alembic

# Migrations
docker compose exec api alembic upgrade head
docker compose exec api alembic current
docker compose exec api alembic revision --autogenerate -m "describe change"

# Frontend tests / typecheck (on the host, from ./frontend)
npm install
npm test
npm run typecheck
```

### Worker round trip from the command line

```bash
curl -X POST http://localhost:8000/api/v1/jobs/test \
     -H 'Content-Type: application/json' -d '{"message":"hello"}'
curl http://localhost:8000/api/v1/jobs/<job_id>          # queued → running → succeeded
curl 'http://localhost:8000/api/v1/jobs?status=failed'   # failed-job visibility
curl -X POST http://localhost:8000/api/v1/jobs/<job_id>/retry
```

`{"fail": true}` makes the test task fail on purpose, so you can check that failures show up in the jobs list.

## Environment

All configuration lives in `backend/app/core/config.py` and is read from environment
variables; see [.env.example](.env.example) for every variable and its default.
Inside Docker, `DATABASE_URL`, `REDIS_URL` and `LOCAL_STORAGE_PATH` are overridden with
container-network values in `docker-compose.yml`.

**Secrets:** `GEMINI_API_KEY` is read by the backend only. The frontend container gets no
`env_file`, the browser talks only to our API, and a frontend test fails if the key name
or a Gemini endpoint appears anywhere in frontend source.

## Data handling (prototype)

- Uploaded originals are never modified; storage refuses to overwrite an existing key by default.
- Images live on disk under `./storage` (git-ignored), never in PostgreSQL.
- Logs carry IDs, counts and timings, never answer text or document contents.
- Deleting an answer sheet cascades its database rows; its files are removed via
  `StorageBackend.delete_prefix`. Retention policy and the deletion endpoint arrive with
  ingestion (Phase 1).

## Later sections (filled in as phases land)

Uploading documents, running a Gemini experiment, generating/approving a rubric and
evaluating answers are documented when Phases 1–5 are implemented.
