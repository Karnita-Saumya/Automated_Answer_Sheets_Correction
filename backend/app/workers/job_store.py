"""Worker-side Job status persistence (synchronous SQLAlchemy).

State machine:  queued -> running -> (retrying -> running)* -> succeeded | failed
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from app.database.connection import sync_session_scope
from app.database.models import Job, JobStatus

logger = logging.getLogger(__name__)

MAX_ERROR_LENGTH = 2000


@dataclass(frozen=True, slots=True)
class AttemptStart:
    should_run: bool
    attempt: int
    cached_result: dict[str, Any] | None = None


def _now() -> datetime:
    return datetime.now(UTC)


def _load(session, job_id: str | uuid.UUID) -> Job:  # noqa: ANN001
    job = session.execute(
        select(Job).where(Job.id == uuid.UUID(str(job_id))).with_for_update()
    ).scalar_one_or_none()
    if job is None:
        raise LookupError(f"Job {job_id} does not exist")
    return job


def start_attempt(job_id: str | uuid.UUID, celery_task_id: str | None) -> AttemptStart:
    """Mark the job running. Returns should_run=False if it already succeeded
    (duplicate delivery after acks_late redelivery) so work is never repeated."""
    with sync_session_scope() as session:
        job = _load(session, job_id)
        if job.status == JobStatus.SUCCEEDED:
            logger.info("job_already_succeeded_skipping", extra={"job_id": str(job.id)})
            return AttemptStart(False, job.attempt_count, job.result_json)
        job.status = JobStatus.RUNNING
        job.attempt_count += 1
        job.celery_task_id = celery_task_id
        job.started_at = job.started_at or _now()
        job.error_message = None
        job.error_type = None
        logger.info("job_started", extra={"job_id": str(job.id), "attempt": job.attempt_count})
        return AttemptStart(True, job.attempt_count)


def mark_succeeded(job_id: str | uuid.UUID, result: dict[str, Any] | None) -> None:
    with sync_session_scope() as session:
        job = _load(session, job_id)
        if job.status == JobStatus.SUCCEEDED:
            return
        job.status = JobStatus.SUCCEEDED
        job.result_json = result
        job.completed_at = _now()
        logger.info("job_succeeded", extra={"job_id": str(job.id), "attempt": job.attempt_count})


def mark_retrying(job_id: str | uuid.UUID, exc: BaseException) -> None:
    with sync_session_scope() as session:
        job = _load(session, job_id)
        job.status = JobStatus.RETRYING
        job.error_type = type(exc).__name__
        job.error_message = _truncate(str(exc))
        logger.warning(
            "job_retrying",
            extra={
                "job_id": str(job.id),
                "attempt": job.attempt_count,
                "error_type": job.error_type,
            },
        )


def mark_failed(job_id: str | uuid.UUID, exc: BaseException) -> None:
    with sync_session_scope() as session:
        job = _load(session, job_id)
        job.status = JobStatus.FAILED
        job.error_type = type(exc).__name__
        job.error_message = _truncate(str(exc)) or job.error_type
        job.completed_at = _now()
        logger.error(
            "job_failed",
            extra={
                "job_id": str(job.id),
                "attempt": job.attempt_count,
                "error_type": job.error_type,
            },
        )


def _truncate(message: str) -> str:
    return message if len(message) <= MAX_ERROR_LENGTH else message[: MAX_ERROR_LENGTH - 3] + "..."
