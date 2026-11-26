"""Celery application.

Reliability settings:
- acks_late + reject_on_worker_lost: a task whose worker dies is redelivered, not lost.
  Because a task may therefore run more than once, every task must be idempotent
  (see `TrackedTask`, which skips jobs that already succeeded).
- prefetch_multiplier=1: long-running model calls don't hoard queued work.
"""

import logging

from celery import Celery, signals
from kombu import Queue

from app.core.config import get_settings
from app.core.logging import configure_logging, job_id_var, request_id_var

settings = get_settings()

celery_app = Celery(
    "answer_evaluation_lab",
    broker=settings.broker_url,
    backend=settings.result_backend,
    include=["app.workers.tasks.system"],
)

DEFAULT_QUEUE = "default"

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_concurrency=settings.max_worker_concurrency,
    task_default_queue=DEFAULT_QUEUE,
    # Queues are declared up front so later phases can route heavy work (OpenCV, Gemini)
    # to dedicated workers without changing task code.
    task_queues=[Queue(DEFAULT_QUEUE)],
    task_soft_time_limit=settings.task_soft_time_limit_seconds,
    task_time_limit=settings.task_time_limit_seconds,
    result_expires=60 * 60 * 24,
    broker_connection_retry_on_startup=True,
    worker_hijack_root_logger=False,
    task_track_started=True,
)


@signals.setup_logging.connect
def _setup_logging(**_: object) -> None:
    configure_logging(settings.log_level, settings.log_json)
    # Celery's tracer logs every task's kwargs and return value at INFO. Return values may
    # contain transcriptions in later phases, so keep only its warnings/errors; job_store
    # logs start/success/failure with IDs only. Convention: task kwargs carry IDs, never
    # document content.
    logging.getLogger("celery.app.trace").setLevel(logging.WARNING)


@signals.before_task_publish.connect
def _propagate_request_id(headers: dict | None = None, **_: object) -> None:
    """Carry the HTTP request ID into the task so worker logs correlate with the API call."""
    if headers is not None and (rid := request_id_var.get()):
        headers.setdefault("request_id", rid)


@signals.task_prerun.connect
def _bind_task_context(task: object = None, kwargs: dict | None = None, **_: object) -> None:
    request = getattr(task, "request", None)
    request_id_var.set(getattr(request, "request_id", None) if request else None)
    job_id_var.set(str(kwargs["job_id"]) if kwargs and "job_id" in kwargs else None)


@signals.task_postrun.connect
def _clear_task_context(**_: object) -> None:
    request_id_var.set(None)
    job_id_var.set(None)


logging.getLogger(__name__).debug("celery_app_configured")
