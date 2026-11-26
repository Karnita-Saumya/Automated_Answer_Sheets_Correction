"""OCR experiments: one ProcessingRun per (page, variant, model, prompt version).

Runs are never overwritten by other models; each is independently traceable.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.database.models.enums import ExperimentStatus, RunStatus


class Experiment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "experiments"

    exam_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("exams.id", ondelete="SET NULL"), index=True
    )
    name: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[ExperimentStatus] = mapped_column(
        str_enum(ExperimentStatus, "experiment_status"),
        default=ExperimentStatus.PENDING,
        index=True,
    )
    # Snapshot of the requested matrix (pages x variants x models, prompt version).
    config_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    runs: Mapped[list["ProcessingRun"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan"
    )


class ProcessingRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "processing_runs"
    __table_args__ = (
        UniqueConstraint("experiment_id", "page_id", "variant_id", "model_id", "prompt_version"),
        CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="latency_non_negative"),
    )

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    page_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pages.id", ondelete="CASCADE"), index=True
    )
    variant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("image_variants.id", ondelete="CASCADE"), index=True
    )
    model_id: Mapped[str] = mapped_column(String(128), index=True)
    prompt_version: Mapped[str] = mapped_column(String(64))
    status: Mapped[RunStatus] = mapped_column(
        str_enum(RunStatus, "run_status"), default=RunStatus.PENDING, index=True
    )
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    # Actual token usage as reported by the provider (never estimated here).
    usage_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    experiment: Mapped[Experiment] = relationship(back_populates="runs")
    ocr_result: Mapped["OCRResult | None"] = relationship(
        back_populates="processing_run", cascade="all, delete-orphan", uselist=False
    )


class OCRResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "ocr_results"

    # unique=True => a retried run can never produce a second result.
    processing_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("processing_runs.id", ondelete="CASCADE"), unique=True
    )
    transcription_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    schema_version: Mapped[str | None] = mapped_column(String(32))

    processing_run: Mapped[ProcessingRun] = relationship(back_populates="ocr_result")
