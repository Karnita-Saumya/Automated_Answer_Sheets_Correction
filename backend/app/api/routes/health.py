"""Liveness (`/health`) and readiness (`/health/ready`) probes.

Liveness never touches dependencies. Readiness checks PostgreSQL and Redis and returns 503
if either is down, with per-dependency status so the UI can say *what* is broken.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.api.dependencies import DbSession, RedisDep, SettingsDep
from app.schemas.health import DependencyCheck, LivenessResponse, ReadinessResponse

router = APIRouter(tags=["health"])

CHECK_TIMEOUT_SECONDS = 2.0
APP_VERSION = "0.1.0"


async def run_check(probe: Callable[[], Awaitable[object]]) -> DependencyCheck:
    started = time.perf_counter()
    try:
        await asyncio.wait_for(probe(), timeout=CHECK_TIMEOUT_SECONDS)
    except TimeoutError:
        return DependencyCheck(status="error", error=f"timed out after {CHECK_TIMEOUT_SECONDS}s")
    except Exception as exc:  # noqa: BLE001 - any failure means "not ready"
        return DependencyCheck(status="error", error=type(exc).__name__)
    return DependencyCheck(status="ok", latency_ms=round((time.perf_counter() - started) * 1000, 2))


@router.get("/health", response_model=LivenessResponse)
async def liveness(settings: SettingsDep) -> LivenessResponse:
    return LivenessResponse(
        service=settings.app_name, environment=settings.app_env, version=APP_VERSION
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
)
async def readiness(
    response: Response, session: DbSession, redis: RedisDep, settings: SettingsDep
) -> ReadinessResponse:
    database, redis_check = await asyncio.gather(
        run_check(lambda: session.execute(text("SELECT 1"))),
        run_check(redis.ping),
    )
    checks = {"database": database, "redis": redis_check}
    ready = all(c.status == "ok" for c in checks.values())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        checks=checks,
        gemini_configured=settings.gemini_configured,
    )
