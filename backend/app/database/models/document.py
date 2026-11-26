"""Answer sheets, their pages and derived image variants.

Binary image data never lives in PostgreSQL: rows store storage keys resolved through
`app.storage`. The original upload is never modified; every derived image (including the
untouched "original" variant, which points at the original key) is an ImageVariant row.
"""

import uuid
from typing import Any

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.database.models.enums import AnswerSheetStatus, PageStatus


class AnswerSheet(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "answer_sheets"

    exam_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), index=True
    )
    # Opaque roll/registration number supplied by the operator; no other PII is stored.
    external_student_id: Mapped[str | None] = mapped_column(String(128), index=True)
    status: Mapped[AnswerSheetStatus] = mapped_column(
        str_enum(AnswerSheetStatus, "answer_sheet_status"),
        default=AnswerSheetStatus.UPLOADED,
        index=True,
    )
    original_filename: Mapped[str | None] = mapped_column(String(255))

    pages: Mapped[list["Page"]] = relationship(
        back_populates="answer_sheet", cascade="all, delete-orphan", order_by="Page.page_number"
    )


class Page(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pages"
    __table_args__ = (
        UniqueConstraint("answer_sheet_id", "page_number"),
        CheckConstraint("page_number >= 1", name="page_number_positive"),
    )

    answer_sheet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("answer_sheets.id", ondelete="CASCADE"), index=True
    )
    page_number: Mapped[int] = mapped_column(Integer)
    original_file_path: Mapped[str] = mapped_column(String(512))
    mime_type: Mapped[str | None] = mapped_column(String(64))
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    processing_status: Mapped[PageStatus] = mapped_column(
        str_enum(PageStatus, "page_status"), default=PageStatus.PENDING, index=True
    )
    quality_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    answer_sheet: Mapped[AnswerSheet] = relationship(back_populates="pages")
    variants: Mapped[list["ImageVariant"]] = relationship(
        back_populates="page", cascade="all, delete-orphan"
    )


class ImageVariant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "image_variants"
    __table_args__ = (
        # Same filter + same parameters on the same page => same variant (idempotent reruns).
        UniqueConstraint("page_id", "variant_name", "parameters_hash"),
    )

    page_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pages.id", ondelete="CASCADE"), index=True
    )
    variant_name: Mapped[str] = mapped_column(String(64))
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    # sha256 of the canonical JSON of parameters_json.
    parameters_hash: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(String(512))
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)

    page: Mapped[Page] = relationship(back_populates="variants")
