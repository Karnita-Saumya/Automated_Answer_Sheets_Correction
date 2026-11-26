# Architecture

Modular monolith (one FastAPI app) plus a Celery worker that runs the same codebase.
No microservices, no Kubernetes, no agent frameworks.

```mermaid
flowchart LR
    B[Browser<br/>React + Vite] -->|/api, /health<br/>dev-server proxy| A[FastAPI api]
    A -->|async SQLAlchemy| P[(PostgreSQL)]
    A -->|publish task| R[(Redis<br/>broker)]
    R --> W[Celery worker]
    W -->|sync SQLAlchemy<br/>Job status| P
    A & W --> S[[Storage interface<br/>LocalStorage → ./storage]]
    W -. Phase 2+ .-> G[Gemini API<br/>integrations/gemini only]
```

## Backend layout

| Path | Responsibility |
|---|---|
| `app/core/` | `config.py` (pydantic-settings, single source of configuration), `logging.py` (JSON logs + request/job ID context), `exceptions.py` (error types + handlers), `middleware.py` (request IDs) |
| `app/api/` | `routes/` (health, versioned `/api/v1` routers), `dependencies.py` |
| `app/database/` | `connection.py` (async engine for API, sync engine for worker), `models/` (ORM) |
| `app/schemas/` | Pydantic request/response models |
| `app/services/` | One package per pipeline stage: ingestion, preprocessing, ocr, segmentation, rubric, grading, validation. They share data only through persisted records. `jobs.py` handles API-side job creation, enqueueing and retries. |
| `app/integrations/gemini/` | The **only** place Google GenAI SDK calls may live (Phase 2) |
| `app/workers/` | Celery app, `TrackedTask` base class, `job_store` (status persistence), task modules |
| `app/storage/` | `StorageBackend` interface + `LocalStorage` |

## Request handling and errors

- `RequestContextMiddleware` accepts a safe incoming `X-Request-ID` (`[A-Za-z0-9._-]{1,64}`)
  or generates one, binds it to a `ContextVar`, echoes it in the response and logs one line
  per request (method, path, status, duration).
- The request ID is copied into Celery task headers (`before_task_publish`) and rebound in
  the worker (`task_prerun`), so API and worker logs correlate. Jobs also store it.
- Every error uses one envelope:
  `{"error": {"code", "message", "details", "request_id"}}`.
  Validation errors drop submitted values, because they may contain document text. Unhandled
  exceptions return a generic 500 and their details are only logged.

## Health

- `GET /health` is liveness and touches no dependencies.
- `GET /health/ready` checks PostgreSQL (`SELECT 1`) and Redis (`PING`) concurrently, with
  a 2 s timeout each. It returns 503 with per-dependency status when either is down. It also
  reports whether a Gemini key is configured, but never the key itself.

## Database

PostgreSQL 16 with UUID primary keys and `created_at`/`updated_at` columns on every table.
Status columns are VARCHAR + CHECK constraints rather than native enums, which keeps
migrations simple. Constraint names follow a fixed naming convention.

```mermaid
erDiagram
    Exam ||--o{ Question : has
    Exam ||--o{ RubricVersion : versions
    RubricVersion ||--o{ RubricCriterion : contains
    Question ||--o{ RubricCriterion : "scored by"
    Exam ||--o{ AnswerSheet : receives
    AnswerSheet ||--o{ Page : "split into"
    Page ||--o{ ImageVariant : "derived images"
    Exam |o--o{ Experiment : groups
    Experiment ||--o{ ProcessingRun : "page × variant × model"
    Page ||--o{ ProcessingRun : ""
    ImageVariant ||--o{ ProcessingRun : ""
    ProcessingRun ||--o| OCRResult : produces
    AnswerSheet ||--o{ ExtractedAnswer : "segmented into"
    Question ||--o{ ExtractedAnswer : ""
    AnswerSheet ||--o{ EvaluationResult : graded
    RubricVersion ||--o{ EvaluationResult : "graded with"
    Question ||--o{ EvaluationResult : ""
```

`Job` stands alone and links to any entity through `entity_type`/`entity_id`.

Idempotency and traceability constraints:

| Constraint | Guarantees |
|---|---|
| `ocr_results.processing_run_id` UNIQUE | A retried OCR run can never create a second result |
| `processing_runs (experiment, page, variant, model, prompt_version)` UNIQUE | Each model's output is a separate row; nothing is overwritten |
| `image_variants (page, variant_name, parameters_hash)` UNIQUE | Re-running a filter with the same parameters reuses the variant |
| `pages (answer_sheet, page_number)` UNIQUE | No duplicate pages |
| `rubric_versions (exam, version)` UNIQUE + partial unique index on `status='approved'` | At most one approved rubric per exam |
| `extracted_answers (sheet, question)`, `evaluation_results (sheet, rubric_version, question)` UNIQUE | One current answer/grade per question per rubric version |
| `evaluation_results` CHECK `0 ≤ awarded ≤ max` | Mark arithmetic is enforced in the database |
| `jobs.idempotency_key` UNIQUE | A repeated request never creates a second job |

Refinements over the spec's starting schema:
- An `Experiment` table, which `ProcessingRun.experiment_id` needs.
- `ProcessingRun.variant_id` is required. Phase 1 registers the untouched original as an
  `original` variant that points at the original file, so every run references a variant.
- Provenance columns (`model_id`, `prompt_version`) on AI-produced rows.

`tests/test_migrations.py` fails if the ORM models and the migration chain drift apart.

## Background jobs

```mermaid
sequenceDiagram
    participant UI
    participant API
    participant DB as PostgreSQL
    participant Q as Redis
    participant W as Worker
    UI->>API: POST /api/v1/jobs/... 
    API->>DB: INSERT job (queued), COMMIT
    API->>Q: publish task(job_id)
    API-->>UI: 202 {job}
    W->>DB: running, attempt_count += 1
    W->>W: do work
    alt success
        W->>DB: succeeded + result_json
    else RetryableJobError
        W->>DB: retrying + error
        W->>Q: retry with exponential backoff + jitter
    else other error / retries exhausted
        W->>DB: failed + error_type/error_message
    end
    UI->>API: GET /api/v1/jobs/{id} (poll)
```

- The `jobs` table is the source of truth the UI polls. Celery's result backend is only a
  cache.
- The Job row is committed before publishing, so a worker never receives an unknown job.
  If publishing fails, the job is marked `failed` (`EnqueueError`) and the API returns 503.
  A job is never left silently `queued`.
- Celery runs with `acks_late` + `reject_on_worker_lost`, so a crashed worker's task is
  redelivered. `TrackedTask` skips a job that already `succeeded` and returns the stored
  result, so redelivery never repeats work.
- Failed jobs are listed with `GET /api/v1/jobs?status=failed` and can be retried with
  `POST /api/v1/jobs/{id}/retry`.
- The settings for this are `MAX_WORKER_CONCURRENCY`, `TASK_MAX_RETRIES`,
  `TASK_RETRY_BACKOFF_MAX_SECONDS` and the soft/hard time limits. Per-model rate limits
  arrive with the Gemini adapter (Phase 2).
- Conventions: task kwargs carry IDs, never document content. Celery's tracer logger is set
  to WARNING because it logs return values.

## Storage abstraction

Services address files by **keys** (relative POSIX paths), never by filesystem paths.
`LocalStorage`:
- rejects traversal, absolute paths, drive prefixes, backslashes and NUL characters, and
  re-checks that the resolved path stays under the root;
- writes atomically (temp file → `link`/`replace`), so readers never see partial files;
- **refuses to overwrite** an existing key unless `overwrite=True` is passed, which protects
  original uploads;
- supports `delete_prefix` for retention and deletion.

An S3/GCS backend only needs to implement `StorageBackend`; no service changes.

## Frontend

Vite dev server with a proxy (`/api`, `/health` → `API_PROXY_TARGET`). That variable is
server-side only (no `VITE_` prefix). The app shell has a sidebar with seven sections and a
health indicator driven by one shared poller (`BackendHealthProvider`). Sections that later
phases will build show empty states and never fabricated data.

## Future scaling path (not demonstrated by the prototype)

- Route heavy work to dedicated queues (`preprocessing`, `ocr`) and scale workers
  horizontally. Pages are already independent job units.
- Swap `LocalStorage` for object storage, and use pgbouncer and read replicas for PostgreSQL.
- Add per-model token-bucket rate limiting, shared across workers through Redis (Phase 2).
