import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.database.models.enums import JobStatus
from app.schemas.common import ORMModel


class JobRead(ORMModel):
    id: uuid.UUID
    job_type: str
    status: JobStatus
    entity_type: str | None
    entity_id: str | None
    payload_json: dict[str, Any]
    result_json: dict[str, Any] | None
    attempt_count: int
    max_attempts: int
    error_type: str | None
    error_message: str | None
    request_id: str | None
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class JobList(BaseModel):
    items: list[JobRead]
    total: int


class TestJobCreate(BaseModel):
    message: str = Field(default="ping", max_length=200)
    fail: bool = Field(
        default=False, description="Make the task fail, to verify failure visibility."
    )
    idempotency_key: str | None = Field(default=None, max_length=255)
