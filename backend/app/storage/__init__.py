"""File storage behind an interface. Use `get_storage()`; never open paths directly."""

from functools import lru_cache

from app.core.config import get_settings
from app.storage.base import (
    InvalidKeyError,
    ObjectExistsError,
    ObjectNotFoundError,
    StorageBackend,
    StorageError,
    StoredObject,
)
from app.storage.local import LocalStorage


@lru_cache
def get_storage() -> StorageBackend:
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalStorage(settings.local_storage_path)
    raise StorageError(f"Unsupported storage backend: {settings.storage_backend}")


__all__ = [
    "InvalidKeyError",
    "LocalStorage",
    "ObjectExistsError",
    "ObjectNotFoundError",
    "StorageBackend",
    "StorageError",
    "StoredObject",
    "get_storage",
]
