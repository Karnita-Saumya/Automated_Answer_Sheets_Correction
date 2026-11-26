"""API-level unit tests: no database or Redis (dependencies are replaced with fakes)."""

from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI

from app.api.dependencies import get_redis
from app.core.exceptions import NotFoundError
from app.database.connection import get_db_session
from app.main import create_app


class FakeSession:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    async def execute(self, *_: object) -> None:
        if self.fail:
            raise ConnectionRefusedError("db down")


class FakeRedis:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    async def ping(self) -> bool:
        if self.fail:
            raise ConnectionError("redis down")
        return True


def build_app(*, db_fail: bool = False, redis_fail: bool = False) -> FastAPI:
    app = create_app()

    async def fake_session() -> AsyncIterator[FakeSession]:
        yield FakeSession(db_fail)

    app.dependency_overrides[get_db_session] = fake_session
    app.dependency_overrides[get_redis] = lambda: FakeRedis(redis_fail)

    @app.get("/_test/not-found")
    async def _not_found() -> None:
        raise NotFoundError("Thing 42 not found")

    @app.get("/_test/crash")
    async def _crash() -> None:
        raise RuntimeError("secret internal detail")

    @app.get("/_test/typed")
    async def _typed(n: int) -> dict[str, int]:
        return {"n": n}

    return app


def client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def test_liveness() -> None:
    async with client(build_app()) as c:
        r = await c.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_readiness_ok_when_dependencies_up() -> None:
    async with client(build_app()) as c:
        r = await c.get("/health/ready")
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "ready"
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["redis"]["status"] == "ok"
    assert isinstance(body["gemini_configured"], bool)


@pytest.mark.parametrize(
    ("db_fail", "redis_fail", "broken"),
    [(True, False, "database"), (False, True, "redis")],
)
async def test_readiness_503_names_the_broken_dependency(
    db_fail: bool, redis_fail: bool, broken: str
) -> None:
    async with client(build_app(db_fail=db_fail, redis_fail=redis_fail)) as c:
        r = await c.get("/health/ready")
    body = r.json()
    assert r.status_code == 503
    assert body["status"] == "not_ready"
    assert body["checks"][broken]["status"] == "error"
    assert body["checks"][broken]["error"]


async def test_request_id_is_generated_and_echoed() -> None:
    async with client(build_app()) as c:
        generated = await c.get("/health")
        supplied = await c.get("/health", headers={"X-Request-ID": "trace-abc.1"})
        unsafe = await c.get("/health", headers={"X-Request-ID": "bad id\nwith newline"})
    assert len(generated.headers["X-Request-ID"]) == 32
    assert supplied.headers["X-Request-ID"] == "trace-abc.1"
    assert unsafe.headers["X-Request-ID"] != "bad id\nwith newline"


async def test_app_error_uses_error_envelope() -> None:
    async with client(build_app()) as c:
        r = await c.get("/_test/not-found", headers={"X-Request-ID": "rid-1"})
    assert r.status_code == 404
    assert r.json() == {
        "error": {
            "code": "not_found",
            "message": "Thing 42 not found",
            "details": None,
            "request_id": "rid-1",
        }
    }


async def test_unknown_route_uses_error_envelope() -> None:
    async with client(build_app()) as c:
        r = await c.get("/does-not-exist")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "http_404"


async def test_validation_error_envelope_does_not_echo_input() -> None:
    async with client(build_app()) as c:
        r = await c.get("/_test/typed", params={"n": "student answer text"})
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["code"] == "validation_error"
    assert "student answer text" not in r.text


async def test_unhandled_error_is_generic_500_with_request_id() -> None:
    async with client(build_app()) as c:
        r = await c.get("/_test/crash", headers={"X-Request-ID": "rid-crash"})
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert r.json()["error"]["request_id"] == "rid-crash"
    assert "secret internal detail" not in r.text


async def test_cors_allows_configured_origin_only() -> None:
    async with client(build_app()) as c:
        ok = await c.get("/health", headers={"Origin": "http://localhost:5173"})
        bad = await c.get("/health", headers={"Origin": "http://evil.example"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


async def test_openapi_lists_v1_routes() -> None:
    async with client(build_app()) as c:
        paths = (await c.get("/openapi.json")).json()["paths"]
    assert "/api/v1/jobs/test" in paths
    assert "/api/v1/jobs/{job_id}/retry" in paths
