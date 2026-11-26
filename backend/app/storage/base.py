"""Storage interface.

Services address files by *keys* (POSIX-style relative paths such as
`answer_sheets/<sheet_id>/pages/0001/original.png`), never by filesystem paths, so the
local backend can later be swapped for S3/GCS without touching OCR or grading code.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import PurePosixPath


class StorageError(Exception):
    pass


class ObjectNotFoundError(StorageError):
    pass


class ObjectExistsError(StorageError):
    """Raised when writing to an existing key without `overwrite=True`.

    Default-deny overwriting is what protects original uploads from being replaced.
    """


class InvalidKeyError(StorageError):
    pass


@dataclass(frozen=True, slots=True)
class StoredObject:
    key: str
    size_bytes: int
    sha256: str
    content_type: str | None = None


def normalize_key(key: str) -> str:
    """Validate and normalize a storage key; rejects traversal and absolute paths."""
    if not key or "\x00" in key or "\\" in key:
        raise InvalidKeyError("Storage key is empty or contains forbidden characters")
    path = PurePosixPath(key)
    if path.is_absolute() or any(part in ("", ".", "..") for part in key.split("/")):
        raise InvalidKeyError("Storage key must be a relative path without '.' or '..' segments")
    if ":" in path.parts[0]:  # e.g. "C:" drive prefixes
        raise InvalidKeyError("Storage key must not contain a drive prefix")
    return str(path)


class StorageBackend(ABC):
    @abstractmethod
    def save(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
        overwrite: bool = False,
    ) -> StoredObject: ...

    @abstractmethod
    def read(self, key: str) -> bytes: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete one object. Deleting a missing key is not an error."""

    @abstractmethod
    def delete_prefix(self, prefix: str) -> int:
        """Delete every object under `prefix` (used for retention/deletion). Returns count."""

    @abstractmethod
    def size(self, key: str) -> int: ...

    @abstractmethod
    def healthcheck(self) -> None:
        """Raise StorageError if the backend is not usable."""
