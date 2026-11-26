# Handwritten Answer Sheet Evaluation Lab

Prototype: Gemini se handwritten Hindi/English answer sheets OCR karna, models aur
OpenCV preprocessing variants compare karna, question paper + model answer se rubric
banana, aur evidence ke saath grading karna.

Scope: max 10 pages (prototype). Architecture ~6M pages tak scale ho sake, lekin
prototype me ye demonstrate nahi hota, isliye is throughput ka claim kabhi mat karo.

Full spec: docs/MASTER_SPEC.md (jis phase pe kaam ho raha hai uska section padho).
Progress tracking: PROGRESS.md (har session ki shuruat me padho, end me update karo).

## Stack
- Backend: Python 3.12+, FastAPI, OpenCV, Pillow, PyMuPDF, google-genai
  (deprecated google-generativeai NAHI), Pydantic, SQLAlchemy (async), Alembic,
  PostgreSQL, Celery, Redis
- Frontend: React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Lucide icons
- Infra: Docker, Docker Compose, local storage behind an abstraction
- Architecture: modular monolith + Celery worker
- NO Kubernetes, microservices, LangChain, LangGraph, vector DB, agent frameworks

## Non-negotiable rules
1. Original uploaded images kabhi modify/overwrite mat karo.
2. Preprocessing, OCR, segmentation, rubric, grading = alag independent services.
3. Har important AI response Pydantic se validate ho.
4. Ek model ka output doosre se overwrite nahi hoga; har run traceable ho.
5. Saare prompts versioned (ocr_v1, segmentation_v1, rubric_v1, grading_v1); prompt
   version har AI result ke saath store ho.
6. OCR me Hindi ko English me translate mat karo; script aur wording preserve karo.
7. Grading evidence student ke extracted answer me actually exist kare.
8. Silent failures nahi: errors, retries, timeouts, unavailable models visible hon.
9. Usage/cost track karo; pricing ya usage missing ho to cost invent mat karo.
   Actual usage aur estimated cost clearly alag label karo.
10. Privacy: Gemini API key sirf backend me, logs me full student answers nahi,
    file type/size validate, filenames sanitize, retention/deletion document karo.
11. Saari Gemini calls sirf backend/app/integrations/gemini/ ke andar.
12. Model IDs configurable (registry + env), services me hard-code nahi.
13. App me fake/hardcoded AI responses nahi; mocks sirf automated tests me.
14. Overengineer mat karo, lekin disposable code bhi mat likho.
15. Model ka self-reported confidence calibrated probability nahi hai.
16. Verified reference text ke bina accuracy compute ya claim mat karo.
    Highest-agreement model ko "most accurate" auto-declare mat karo.

## Working method (har phase me)
1. Repo inspect karo aur PROGRESS.md padho.
2. Chhota plan likho: modules, DB changes, dependencies, integration risks.
3. Real functionality implement karo, placeholders nahi.
4. Validate: tests run karo, imports/types/schemas/migrations check karo, errors fix karo
   phir aage badho.
5. README.md, ARCHITECTURE.md, PROGRESS.md update karo.
6. Phase report do: kya bana, files created/modified, run kaise kare, naye env vars,
   tests aur results, known limitations, next phase ki dependencies.

Reasonable engineering decisions khud lo, baar-baar approval mat maango.
Scope se bahar ke features (student registration, payments, notifications, multi-tenant
admin, general agents) mat banao.

## Commands (Phase 0 me confirmed)
- Start all: `docker compose up --build` (api migrations khud apply karta hai)
- Backend tests: `docker compose exec api pytest` (integration tests `answer_eval_test` DB use karte hain)
- Backend lint: `docker compose exec api ruff check app tests alembic` / `ruff format ...`
- Migrations: `docker compose exec api alembic upgrade head`;
  new: `docker compose exec api alembic revision --autogenerate -m "..."`
- Frontend tests/types (host, `frontend/` me): `npm test`, `npm run typecheck`
- Frontend: http://localhost:5173 | API docs: http://localhost:8000/docs

## Conventions (Phase 0 se)
- Background kaam = `Job` row + `TrackedTask` Celery task (`job_id` kwarg; transient errors ke
  liye `RetryableJobError`). Task kwargs me sirf IDs, document content kabhi nahi.
- Files sirf `app.storage.get_storage()` keys se; originals `overwrite=False` (default).
- Errors `app.core.exceptions.AppError` subclasses se; envelope `{"error": {...}}`.
- Schema change = model edit + autogenerate migration; `tests/test_migrations.py` drift pakadta hai.

## Secrets
- `.env` kabhi commit mat karo. `.env.example` me sirf placeholders.
- GEMINI_API_KEY frontend bundle me kabhi nahi aani chahiye.
