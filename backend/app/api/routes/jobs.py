"""Background job status endpoints (polled by the frontend)."""

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import DbSession
from app.database.models import JobStatus
from app.schemas.common import ErrorResponse
from app.schemas.job import JobList, JobRead, TestJobCreate
from app.services import jobs as job_service
from app.workers.tasks.system import PING_TASK

router = APIRouter(prefix="/jobs", tags=["jobs"])

_ERRORS = {
    404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
    503: {"model": ErrorResponse},
}


@router.post(
    "/test", response_model=JobRead, status_code=status.HTTP_202_ACCEPTED, responses=_ERRORS
)
async def create_test_job(body: TestJobCreate, session: DbSession) -> JobRead:
    """Enqueue the `system.ping` task: proves API -> Redis -> worker -> DB round trip."""
    job = await job_service.create_and_enqueue(
        session,
        job_type=PING_TASK,
        payload={"message": body.message, "fail": body.fail},
        idempotency_key=body.idempotency_key,
    )
    return JobRead.model_validate(job)


@router.get("", response_model=JobList)
async def list_jobs(
    session: DbSession,
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    job_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> JobList:
    items, total = await job_service.list_jobs(
        session, status=status_filter, job_type=job_type, limit=limit, offset=offset
    )
    return JobList(items=[JobRead.model_validate(j) for j in items], total=total)


@router.get("/{job_id}", response_model=JobRead, responses=_ERRORS)
async def get_job(job_id: uuid.UUID, session: DbSession) -> JobRead:
    return JobRead.model_validate(await job_service.get_job(session, job_id))


@router.post(
    "/{job_id}/retry",
    response_model=JobRead,
    status_code=status.HTTP_202_ACCEPTED,
    responses=_ERRORS,
)
async def retry_job(job_id: uuid.UUID, session: DbSession) -> JobRead:
    return JobRead.model_validate(await job_service.retry_job(session, job_id))
