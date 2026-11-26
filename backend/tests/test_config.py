from app.core.config import Settings, to_sync_url


def test_allowed_origins_parses_comma_separated_list() -> None:
    s = Settings(allowed_origins="http://localhost:5173, http://127.0.0.1:5173 ,")
    assert s.allowed_origins_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_empty_gemini_key_means_not_configured() -> None:
    assert Settings(gemini_api_key="").gemini_configured is False
    assert Settings(gemini_api_key="   ").gemini_configured is False
    assert Settings(gemini_api_key="abc").gemini_configured is True


def test_gemini_key_is_never_rendered() -> None:
    s = Settings(gemini_api_key="super-secret-value")
    assert "super-secret-value" not in repr(s)
    assert "super-secret-value" not in s.model_dump_json()


def test_sync_url_swaps_driver_only() -> None:
    url = "postgresql+asyncpg://u:p@db:5432/x"
    assert to_sync_url(url) == "postgresql+psycopg://u:p@db:5432/x"
    assert Settings(database_url=url).sync_database_url == "postgresql+psycopg://u:p@db:5432/x"


def test_broker_defaults_to_redis_url() -> None:
    s = Settings(redis_url="redis://r:6379/1", celery_broker_url=None)
    assert s.broker_url == "redis://r:6379/1"
    assert Settings(celery_broker_url="redis://other/2").broker_url == "redis://other/2"


def test_upload_size_in_bytes() -> None:
    assert Settings(max_upload_size_mb=2).max_upload_size_bytes == 2 * 1024 * 1024
