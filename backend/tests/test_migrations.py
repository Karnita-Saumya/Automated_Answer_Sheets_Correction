"""The migration chain must create exactly the schema the ORM models describe."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app.core.config import get_settings
from app.database.models import Base

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {
    "exams",
    "questions",
    "rubric_versions",
    "rubric_criteria",
    "answer_sheets",
    "pages",
    "image_variants",
    "experiments",
    "processing_runs",
    "ocr_results",
    "extracted_answers",
    "evaluation_results",
    "jobs",
}


@pytest.fixture
def sync_engine(migrated_db: None):  # noqa: ANN201
    engine = create_engine(get_settings().sync_database_url)
    yield engine
    engine.dispose()


def test_all_tables_exist(sync_engine) -> None:  # noqa: ANN001
    tables = set(inspect(sync_engine).get_table_names())
    assert EXPECTED_TABLES <= tables


def test_models_and_migrations_are_in_sync(sync_engine) -> None:  # noqa: ANN001
    with sync_engine.connect() as conn:
        diff = compare_metadata(
            MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata
        )
    assert diff == [], f"Models differ from migrations; generate a new revision: {diff}"


def test_key_idempotency_constraints(sync_engine) -> None:  # noqa: ANN001
    insp = inspect(sync_engine)

    def unique_sets(table: str) -> set[tuple[str, ...]]:
        cols = {tuple(u["column_names"]) for u in insp.get_unique_constraints(table)}
        cols |= {tuple(i["column_names"]) for i in insp.get_indexes(table) if i["unique"]}
        return cols

    assert ("processing_run_id",) in unique_sets("ocr_results")
    assert ("page_id", "variant_name", "parameters_hash") in unique_sets("image_variants")
    assert ("experiment_id", "page_id", "variant_id", "model_id", "prompt_version") in unique_sets(
        "processing_runs"
    )
    assert ("answer_sheet_id", "page_number") in unique_sets("pages")
    assert ("idempotency_key",) in unique_sets("jobs")
