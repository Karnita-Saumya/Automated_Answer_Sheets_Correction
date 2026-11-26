"""Question-wise extracted answers and rubric-based evaluation results."""

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.database.models.enums import MappingStatus, ReviewStatus
from app.database.models.exam import MARKS


class ExtractedAnswer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "extracted_answers"
    __table_args__ = (UniqueConstraint("answer_sheet_id", "question_id"),)

    answer_sheet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("answer_sheets.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    answer_text: Mapped[str | None] = mapped_column(Text)
    # [{"page_id": ..., "page_number": ..., "ocr_result_id": ...}, ...]
    source_pages_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    mapping_status: Mapped[MappingStatus] = mapped_column(
        str_enum(MappingStatus, "mapping_status"), default=MappingStatus.UNMAPPED, index=True
    )
    model_id: Mapped[str | None] = mapped_column(String(128))
    prompt_version: Mapped[str | None] = mapped_column(String(64))


class EvaluationResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "evaluation_results"
    __table_args__ = (
        UniqueConstraint("answer_sheet_id", "rubric_version_id", "question_id"),
        CheckConstraint(
            "awarded_marks IS NULL OR (awarded_marks >= 0 AND awarded_marks <= max_marks)",
            name="awarded_marks_in_range",
        ),
    )

    answer_sheet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("answer_sheets.id", ondelete="CASCADE"), index=True
    )
    rubric_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rubric_versions.id", ondelete="RESTRICT"), index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    # Null when grading failed or the answer is waiting for manual marks.
    awarded_marks: Mapped[Decimal | None] = mapped_column(MARKS)
    max_marks: Mapped[Decimal] = mapped_column(MARKS)
    explanation: Mapped[str | None] = mapped_column(Text)
    evidence_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    review_status: Mapped[ReviewStatus] = mapped_column(
        str_enum(ReviewStatus, "review_status"), default=ReviewStatus.NEEDS_REVIEW, index=True
    )
    review_reasons_json: Mapped[list[str]] = mapped_column(JSONB, default=list)
    model_id: Mapped[str | None] = mapped_column(String(128))
    prompt_version: Mapped[str | None] = mapped_column(String(64))
