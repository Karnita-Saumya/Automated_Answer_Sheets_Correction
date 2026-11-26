"""Job status persistence: TrackedTask state machine (run eagerly, against the test DB)
and the job API with the broker publish call stubbed out."""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Job, JobStatus
from app.main import create_app
from app.services import jobs as job_service
from app.workers.celery_app import celery_app
from app.workers.errors import RetryableJobError
from app.workers.tasks.system import ping
from app.workers.tracked_task import TrackedTask

pytestmark = pytest.mark.integration


async def _new_job(session: AsyncSession, job_type: str = "system.ping", **payload: object) -> Job:
    job = Job(job_type=job_type, status=JobStatus.QUEUED, payload_json=dict(payload))
    session.add(job)
    await session.commit()
    return job


async def _reload(session: AsyncSession, job: Job) -> Job:
    await session.refresh(job)
    return job


async def test_ping_success_persists_result(db_session: AsyncSession) -> None:
    job = await _new_job(db_session)
    result = ping.apply(kwargs={"job_id": str(job.id), "message": "hello"})
    assert result.successful()

    job = await _reload(db_session, job)
    assert job.status == JobStatus.SUCCEEDED
    assert job.attempt_count == 1
    assert job.result_json["pong"] is True
    assert job.result_json["echo"] == "hello"
    assert job.started_at is not None and job.completed_at is not None
    assert job.error_message is None


async def test_permanent_failure_is_visible(db_session: AsyncSession) -> None:
    job = await _new_job(db_session)
    result = ping.apply(kwargs={"job_id": str(job.id), "fail": True})
    assert result.failed()

    job = await _reload(db_session, job)
    assert job.status == JobStatus.FAILED
    assert job.attempt_count == 1  # permanent errors are not retried
    assert job.error_type == "PermanentJobError"
    assert "Failure requested" in job.error_message
    assert job.completed_at is not None


async def test_redelivered_succeeded_job_is_not_rerun(db_session: AsyncSession) -> None:
    job = await _new_job(db_session)
    first = ping.apply(kwargs={"job_id": str(job.id), "message": "once"}).get()
    again = ping.apply(kwargs={"job_id": str(job.id), "message": "twice"}).get()

    job = await _reload(db_session, job)
    assert again == first  # cached result returned, work not repeated
    assert job.attempt_count == 1
    assert job.result_json["echo"] == "once"


_flaky_calls: dict[str, int] = {}


@celery_app.task(
    name="tests.flaky", base=TrackedTask, bind=True, max_retries=2, retry_backoff=False
)
def flaky(self: TrackedTask, *, job_id: str, failures: int) -> dict[str, int]:
    _flaky_calls[job_id] = _flaky_calls.get(job_id, 0) + 1
    if _flaky_calls[job_id] <= failures:
        raise RetryableJobError("transient")
    return {"calls": _flaky_calls[job_id]}


async def test_transient_errors_are_retried_then_succeed(db_session: AsyncSession) -> None:
    job = await _new_job(db_session, "tests.flaky")
    flaky.apply(kwargs={"job_id": str(job.id), "failures": 1})

    job = await _reload(db_session, job)
    assert job.status == JobStatus.SUCCEEDED
    assert job.attempt_count == 2
    assert job.result_json == {"calls": 2}


async def test_retries_exhausted_marks_failed(db_session: AsyncSession) -> None:
    job = await _new_job(db_session, "tests.flaky")
    flaky.apply(kwargs={"job_id": str(job.id), "failures": 10})

    job = await _reload(db_session, job)
    assert job.status == JobStatus.FAILED
    assert job.attempt_count == 3  # 1 try + max_retries=2
    assert job.error_type == "RetryableJobError"


# --- API --------------------------------------------------------------------


@pytest.fixture
def published(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    calls: list[dict] = []

    def fake_send_task(name: str, kwargs: dict, task_id: str) -> None:
        calls.append({"name": name, "kwargs": kwargs, "task_id": task_id})

    monkeypatch.setattr(job_service.celery_app, "send_task", fake_send_task)
    return calls


@pytest.fixture
async def api(migrated_db: None):  # noqa: ANN201
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://test"
    ) as c:
        yield c


async def test_create_test_job_enqueues_and_is_pollable(api, published) -> None:  # noqa: ANN001
    r = await api.post("/api/v1/jobs/test", json={"message": "hi"})
    assert r.status_code == 202
    job = r.json()
    assert job["status"] == "queued"
    assert job["job_type"] == "system.ping"
    assert published == [
        {
            "name": "system.ping",
            "kwargs": {"message": "hi", "fail": False, "job_id": job["id"]},
            "task_id": published[0]["task_id"],
        }
    ]

    polled = await api.get(f"/api/v1/jobs/{job['id']}")
    assert polled.status_code == 200
    assert polled.json()["id"] == job["id"]


async def test_idempotency_key_returns_same_job(api, published) -> None:  # noqa: ANN001
    key = f"k-{uuid.uuid4()}"
    a = (await api.post("/api/v1/jobs/test", json={"idempotency_key": key})).json()
    b = (await api.post("/api/v1/jobs/test", json={"idempotency_key": key})).json()
    assert a["id"] == b["id"]
    assert len(published) == 1


async def test_broker_down_marks_job_failed_and_returns_503(
    api,
    monkeypatch: pytest.MonkeyPatch,  # noqa: ANN001
) -> None:
    def broken(*_: object, **__: object) -> None:
        raise ConnectionError("redis unreachable")

    monkeypatch.setattr(job_service.celery_app, "send_task", broken)
    r = await api.post("/api/v1/jobs/test", json={})
    assert r.status_code == 503
    job_id = r.json()["error"]["details"]["job_id"]

    job = (await api.get(f"/api/v1/jobs/{job_id}")).json()
    assert job["status"] == "failed"
    assert job["error_type"] == "EnqueueError"


async def test_failed_job_can_be_retried_and_listed(
    api,
    db_session: AsyncSession,
    published,  # noqa: ANN001
) -> None:
    job = await _new_job(db_session)
    ping.apply(kwargs={"job_id": str(job.id), "fail": True})

    failed = (await api.get("/api/v1/jobs", params={"status": "failed"})).json()
    assert str(job.id) in {j["id"] for j in failed["items"]}

    r = await api.post(f"/api/v1/jobs/{job.id}/retry")
    assert r.status_code == 202
    assert r.json()["status"] == "queued"
    assert r.json()["error_message"] is None
    assert published[-1]["kwargs"]["job_id"] == str(job.id)

    conflict = await api.post(f"/api/v1/jobs/{job.id}/retry")
    assert conflict.status_code == 409


async def test_unknown_job_is_404(api) -> None:  # noqa: ANN001
    r = await api.get(f"/api/v1/jobs/{uuid.uuid4()}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"
