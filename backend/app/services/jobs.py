"""API-side job management: create a Job row, enqueue its Celery task, list, retry.

The Job row is committed *before* the task is published, so a worker can never pick up a
task whose job does not exist yet. If publishing fails, the job is marked failed (never
left silently "queued") and the caller gets a 503.
"""

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ServiceUnavailableError
from app.core.logging import request_id_var
from app.database.models import Job, JobStatus
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def create_and_enqueue(
    session: AsyncSession,
    *,
    job_type: str,
    payload: dict[str, Any],
    entity_type: str | None = None,
    entity_id: str | None = None,
    idempotency_key: str | None = None,
) -> Job:
    if idempotency_key is not None:
        existing = await session.scalar(select(Job).where(Job.idempotency_key == idempotency_key))
        if existing is not None:
            if existing.job_type != job_type:
                raise ConflictError("Idempotency key already used for a different job type")
            return existing

    job = Job(
        job_type=job_type,
        status=JobStatus.QUEUED,
        payload_json=payload,
        entity_type=entity_type,
        entity_id=entity_id,
        idempotency_key=idempotency_key,
        max_attempts=get_settings().task_max_retries + 1,
        request_id=request_id_var.get(),
    )
    session.add(job)
    try:
        await session.commit()
    except IntegrityError:
        # A concurrent request inserted the same idempotency key first.
        await session.rollback()
        existing = await session.scalar(select(Job).where(Job.idempotency_key == idempotency_key))
        if existing is None:
            raise
        return existing
    await _publish(session, job)
    return job


async def retry_job(session: AsyncSession, job_id: uuid.UUID) -> Job:
    job = await get_job(session, job_id)
    if job.status != JobStatus.FAILED:
        raise ConflictError(f"Only failed jobs can be retried (current status: {job.status})")
    job.status = JobStatus.QUEUED
    job.error_message = None
    job.error_type = None
    job.completed_at = None
    job.request_id = request_id_var.get()
    await session.commit()
    await _publish(session, job)
    return job


async def get_job(session: AsyncSession, job_id: uuid.UUID) -> Job:
    job = await session.get(Job, job_id)
    if job is None:
        raise NotFoundError(f"Job {job_id} not found")
    return job


async def list_jobs(
    session: AsyncSession,
    *,
    status: JobStatus | None = None,
    job_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Job], int]:
    query = select(Job)
    if status is not None:
        query = query.where(Job.status == status)
    if job_type is not None:
        query = query.where(Job.job_type == job_type)
    total = await session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = await session.scalars(query.order_by(Job.created_at.desc()).limit(limit).offset(offset))
    return list(rows), total


async def _publish(session: AsyncSession, job: Job) -> None:
    task_id = str(uuid.uuid4())
    kwargs = {**job.payload_json, "job_id": str(job.id)}
    try:
        await run_in_threadpool(celery_app.send_task, job.job_type, kwargs=kwargs, task_id=task_id)
    except Exception as exc:
        logger.exception("job_enqueue_failed", extra={"job_id": str(job.id)})
        job.status = JobStatus.FAILED
        job.error_type = "EnqueueError"
        job.error_message = f"Could not publish task to the broker: {type(exc).__name__}"
        job.completed_at = datetime.now(UTC)
        await session.commit()
        raise ServiceUnavailableError(
            "Task queue is unavailable; the job was recorded as failed and can be retried.",
            details={"job_id": str(job.id)},
        ) from exc
    job.celery_task_id = task_id
    await session.commit()
    logger.info("job_enqueued", extra={"job_id": str(job.id), "job_type": job.job_type})
