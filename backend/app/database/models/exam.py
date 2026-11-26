"""Exam, its questions, and versioned rubrics."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.database.models.enums import ExamStatus, RubricStatus

MARKS = Numeric(7, 2)


class Exam(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "exams"
    __table_args__ = (
        CheckConstraint("total_marks IS NULL OR total_marks >= 0", name="total_marks_non_negative"),
    )

    title: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str | None] = mapped_column(String(255))
    total_marks: Mapped[Decimal | None] = mapped_column(MARKS)
    status: Mapped[ExamStatus] = mapped_column(
        str_enum(ExamStatus, "exam_status"), default=ExamStatus.DRAFT, index=True
    )

    questions: Mapped[list["Question"]] = relationship(
        back_populates="exam", cascade="all, delete-orphan", order_by="Question.display_order"
    )
    rubric_versions: Mapped[list["RubricVersion"]] = relationship(
        back_populates="exam", cascade="all, delete-orphan", order_by="RubricVersion.version"
    )


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("exam_id", "question_number"),
        CheckConstraint("max_marks >= 0", name="max_marks_non_negative"),
    )

    exam_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), index=True
    )
    # String, not int: real papers use labels like "1", "2(a)", "Q3-ii".
    question_number: Mapped[str] = mapped_column(String(32))
    question_text: Mapped[str | None] = mapped_column(Text)
    max_marks: Mapped[Decimal] = mapped_column(MARKS)
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    exam: Mapped[Exam] = relationship(back_populates="questions")


class RubricVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubric_versions"
    __table_args__ = (
        UniqueConstraint("exam_id", "version"),
        CheckConstraint("version >= 1", name="version_positive"),
        # At most one approved rubric per exam.
        Index(
            "uq_rubric_versions_one_approved_per_exam",
            "exam_id",
            unique=True,
            postgresql_where=text("status = 'approved'"),
        ),
    )

    exam_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exams.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[RubricStatus] = mapped_column(
        str_enum(RubricStatus, "rubric_status"), default=RubricStatus.DRAFT
    )
    # Provenance of AI-drafted rubrics (null when written by hand).
    model_id: Mapped[str | None] = mapped_column(String(128))
    prompt_version: Mapped[str | None] = mapped_column(String(64))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    exam: Mapped[Exam] = relationship(back_populates="rubric_versions")
    criteria: Mapped[list["RubricCriterion"]] = relationship(
        back_populates="rubric_version",
        cascade="all, delete-orphan",
        order_by="RubricCriterion.display_order",
    )


class RubricCriterion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "rubric_criteria"
    __table_args__ = (
        CheckConstraint("max_marks >= 0", name="max_marks_non_negative"),
        Index("ix_rubric_criteria_version_question", "rubric_version_id", "question_id"),
    )

    rubric_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rubric_versions.id", ondelete="CASCADE")
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    description: Mapped[str] = mapped_column(Text)
    max_marks: Mapped[Decimal] = mapped_column(MARKS)
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    rubric_version: Mapped[RubricVersion] = relationship(back_populates="criteria")
    question: Mapped[Question] = relationship()
