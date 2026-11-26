# PROGRESS

Har phase ke end me Claude is file ko update kare: status, kya bana, known issues, next steps.

## Status
- [x] Phase 0: Foundation (2026-11-26)
- [ ] Phase 1: Ingestion + OpenCV Preprocessing
- [ ] Phase 2a: Gemini adapter, registry, OCR prompt, schema
- [ ] Phase 2b: Experiment runner + OCR Model Lab UI
- [ ] Phase 3: Answer Segmentation
- [ ] Phase 4: Reference Docs + Rubric
- [ ] Phase 5: Grading
- [ ] Phase 6: Benchmark + Dashboard + Export
- [ ] Phase 7: Integration + Hardening

## Verified model IDs (Phase 2 se pehle bharo)
Google AI Studio / docs se confirm karke yahan likho:
- OCR models: (pending)
- Grading model: (pending)
- Rubric model: (pending)

## Phase Notes
(Har phase complete hone par yahan entry add hogi)

### Phase 0 — Foundation (completed 2026-11-26)
- Implemented:
  - Docker Compose with postgres 16, redis 7, api, worker and frontend. The api runs
    `alembic upgrade head` before uvicorn, and the worker waits for a healthy api.
  - pydantic-settings config (`app/core/config.py`) and a complete `.env.example`.
  - Async SQLAlchemy for the API and sync for the worker. Alembic runs async. Migration
    `0001` holds the full schema: 12 spec tables plus `experiments`, with FKs, indexes,
    unique and CHECK constraints and timestamps.
  - Celery with Redis. The `TrackedTask` base persists Job status
    (queued/running/retrying/succeeded/failed), retries `RetryableJobError` with
    exponential backoff and jitter, and skips jobs that already succeeded when Celery
    redelivers them. `system.ping` is the round-trip test task.
  - Job API: `POST /api/v1/jobs/test`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`,
    `POST /api/v1/jobs/{id}/retry`.
  - `StorageBackend` interface + `LocalStorage`, with atomic writes, no overwriting by
    default, traversal protection and `delete_prefix`.
  - JSON logging with request IDs that carry over into worker logs, a uniform error
    envelope, and central exception handlers.
  - `/health` and `/health/ready` (DB + Redis, 503 with per-dependency detail). CORS is
    driven by `ALLOWED_ORIGINS`.
  - React 19 + Vite 6 + TS + Tailwind v4 + shadcn shell: a sidebar with 7 sections, empty
    states, a backend health indicator, and a worker round-trip test button on Overview.
- Files: `docker-compose.yml`, `.env.example`, `.gitignore`, `docker/postgres/init-test-db.sql`,
  `backend/**` (pyproject, Dockerfile, alembic, app, tests), `frontend/**`, `README.md`,
  `ARCHITECTURE.md`, `PROGRESS.md`.
- How to run: `cp .env.example .env && docker compose up --build`, then open
  http://localhost:5173 (UI) and http://localhost:8000/docs (API).
- Tests:
  - Backend: `docker compose exec api pytest` → **49 passed**: config, storage, logging,
    error envelope, CORS, health, a migration-vs-models drift check, constraint checks, the
    job state machine (success, permanent failure, retry-then-success, retries exhausted,
    redelivery idempotency), and the job API (enqueue, idempotency key, broker down → 503 +
    failed job, retry, 404). `ruff check` is clean.
  - Frontend: `npm test` → **7 passed** (sidebar sections, empty state, health
    ready/degraded/unreachable, no-secrets guard). `tsc -b` and `vite build` are clean, and
    the bundle has no Gemini references.
  - Manual acceptance: `docker compose up --build` brought all 5 services up and migration
    0001 applied. Readiness returned 200 through the frontend proxy. A ping job went
    queued → succeeded (attempt 1) with the request ID propagated to the worker logs. A
    failing job was recorded as failed with `PermanentJobError`, and retrying it recorded
    attempt 2. The frontend container has no GEMINI variable.
- Known limitations:
  - Default model IDs in `.env.example` come from the spec and are **unverified**.
  - No auth: access to uploaded documents is not restricted yet. That arrives with
    ingestion/hardening.
  - The frontend Dockerfile runs the Vite dev server (a dev setup, not a production image).
  - HMR and uvicorn reload in Docker on Windows use polling, which works but is slower.
  - `docker/postgres/init-test-db.sql` only runs on a fresh volume. If an old volume
    exists, create the test DB manually: `docker compose exec postgres createdb -U postgres answer_eval_test`.
- Next phase depends on: `StorageBackend` (original + variant keys), the `Page`/`ImageVariant`
  models (including the "original" variant convention), `TrackedTask` + `jobs` for per-page
  preprocessing jobs, and the `MAX_PAGES_PER_DEMO`/`MAX_UPLOAD_SIZE_MB` settings. OpenCV,
  Pillow and PyMuPDF dependencies get added in Phase 1.

## Known Issues / Open Questions
- Verify Gemini model IDs against current Google docs before Phase 2.
- Auth/access control for documents is not in scope yet. Decide its minimal form before
  Phase 7.

## Decisions Log
- 2026-11-26: Status enums are stored as VARCHAR + CHECK, not native PG enums, to keep
  migrations simple.
- 2026-11-26: The worker uses sync SQLAlchemy (psycopg) on the same DB. The API uses async
  (asyncpg).
- 2026-11-26: The `jobs` table is the job status source of truth. The Celery result backend
  is only a cache.
- 2026-11-26: Added an `experiments` table, and made `processing_runs.variant_id` required
  (the original is registered as an `original` variant).
- 2026-11-26: Vite 6 instead of 7, because Vite 7 needs Node ≥ 20.19 and the host has
  20.16.
- 2026-11-26: Tailwind v4 with shadcn components written by hand (same source as the
  shadcn CLI), so setup needs no interactive CLI.
- 2026-11-26: Celery's `celery.app.trace` logger is set to WARNING because it logs task
  return values (privacy).
