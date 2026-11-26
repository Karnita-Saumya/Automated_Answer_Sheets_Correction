"""Infrastructure tasks.

`system.ping` proves the API -> Redis -> worker -> PostgreSQL round trip and exercises the
Job status pattern every real task follows.
"""

from datetime import UTC, datetime
from typing import Any

from app.workers.celery_app import celery_app
from app.workers.errors import PermanentJobError
from app.workers.tracked_task import TrackedTask

PING_TASK = "system.ping"


@celery_app.task(name=PING_TASK, base=TrackedTask, bind=True)
def ping(
    self: TrackedTask, *, job_id: str, message: str = "ping", fail: bool = False
) -> dict[str, Any]:
    if fail:
        # Lets operators and tests verify that failures surface in the jobs table.
        raise PermanentJobError("Failure requested by caller (test task)")
    return {
        "pong": True,
        "echo": message,
        "worker": self.request.hostname,
        "processed_at": datetime.now(UTC).isoformat(),
    }
