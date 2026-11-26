"""Base class for every Celery task that is backed by a row in the `jobs` table.

Usage:

    @celery_app.task(name="preprocessing.page", base=TrackedTask, bind=True)
    def preprocess_page(self, *, job_id: str, page_id: str) -> dict: ...

Tasks must take `job_id` as a keyword argument and return a JSON-serialisable dict.
"""

import logging
from typing import Any

from celery import Task

from app.core.config import get_settings
from app.workers import job_store
from app.workers.errors import RetryableJobError

logger = logging.getLogger(__name__)
_settings = get_settings()


class TrackedTask(Task):
    autoretry_for = (RetryableJobError,)
    retry_backoff = True  # 1s, 2s, 4s, ... (exponential)
    retry_backoff_max = _settings.task_retry_backoff_max_seconds
    retry_jitter = True
    max_retries = _settings.task_max_retries

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        job_id = kwargs.get("job_id")
        if job_id is None:
            raise TypeError(f"{self.name} must be called with a job_id keyword argument")
        start = job_store.start_attempt(job_id, celery_task_id=self.request.id)
        if not start.should_run:
            return start.cached_result
        return super().__call__(*args, **kwargs)

    def on_success(self, retval: Any, task_id: str, args: tuple, kwargs: dict) -> None:
        job_store.mark_succeeded(kwargs["job_id"], retval)

    def on_retry(self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        job_store.mark_retrying(kwargs["job_id"], exc)

    def on_failure(
        self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: Any
    ) -> None:
        if "job_id" in kwargs:
            job_store.mark_failed(kwargs["job_id"], exc)
