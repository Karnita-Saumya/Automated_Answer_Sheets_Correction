"""All ORM models. Importing this package registers every table on `Base.metadata`."""

from app.database.models.base import Base
from app.database.models.document import AnswerSheet, ImageVariant, Page
from app.database.models.enums import (
    AnswerSheetStatus,
    ExamStatus,
    ExperimentStatus,
    JobStatus,
    MappingStatus,
    PageStatus,
    ReviewStatus,
    RubricStatus,
    RunStatus,
)
from app.database.models.evaluation import EvaluationResult, ExtractedAnswer
from app.database.models.exam import Exam, Question, RubricCriterion, RubricVersion
from app.database.models.job import Job
from app.database.models.ocr import Experiment, OCRResult, ProcessingRun

__all__ = [
    "AnswerSheet",
    "AnswerSheetStatus",
    "Base",
    "EvaluationResult",
    "Exam",
    "ExamStatus",
    "Experiment",
    "ExperimentStatus",
    "ExtractedAnswer",
    "ImageVariant",
    "Job",
    "JobStatus",
    "MappingStatus",
    "OCRResult",
    "Page",
    "PageStatus",
    "ProcessingRun",
    "Question",
    "ReviewStatus",
    "RubricCriterion",
    "RubricStatus",
    "RubricVersion",
    "RunStatus",
]
