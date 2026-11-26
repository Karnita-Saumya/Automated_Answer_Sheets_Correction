"""Versioned API router. Each feature module adds its router here."""

from fastapi import APIRouter

from app.api.routes import jobs

api_v1_router = APIRouter()
api_v1_router.include_router(jobs.router)
