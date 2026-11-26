"""Local-filesystem storage backend (prototype)."""

import hashlib
import os
import shutil
import tempfile
import uuid
from pathlib import Path

from app.storage.base import (
    InvalidKeyError,
    ObjectExistsError,
    ObjectNotFoundError,
    StorageBackend,
    StorageError,
    StoredObject,
    normalize_key,
)


class LocalStorage(StorageBackend):
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / normalize_key(key)).resolve()
        if not path.is_relative_to(self.root):
            raise InvalidKeyError("Storage key resolves outside the storage root")
        return path

    def save(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str | None = None,
        overwrite: bool = False,
    ) -> StoredObject:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write to a temp file in the same directory, then rename: readers never see a
        # half-written file.
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=path.suffix)
        tmp = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            if overwrite:
                os.replace(tmp, path)
            else:
                try:
                    # link() fails if the target exists — atomic "create only".
                    os.link(tmp, path)
                except FileExistsError as exc:
                    raise ObjectExistsError(f"Object already exists: {key}") from exc
                except OSError:
                    # Filesystem without hard links: fall back to check-then-rename.
                    if path.exists():
                        raise ObjectExistsError(f"Object already exists: {key}") from None
                    os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
        return StoredObject(
            key=normalize_key(key),
            size_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            content_type=content_type,
        )

    def read(self, key: str) -> bytes:
        path = self._path(key)
        try:
            return path.read_bytes()
        except FileNotFoundError as exc:
            raise ObjectNotFoundError(f"Object not found: {key}") from exc

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def delete_prefix(self, prefix: str) -> int:
        target = self._path(prefix)
        if target.is_file():
            target.unlink()
            return 1
        if not target.is_dir():
            return 0
        count = sum(1 for p in target.rglob("*") if p.is_file())
        shutil.rmtree(target)
        return count

    def size(self, key: str) -> int:
        try:
            return self._path(key).stat().st_size
        except FileNotFoundError as exc:
            raise ObjectNotFoundError(f"Object not found: {key}") from exc

    def healthcheck(self) -> None:
        probe = f".healthcheck/{uuid.uuid4().hex}"
        try:
            self.save(probe, b"ok")
            self.delete(probe)
        except OSError as exc:
            raise StorageError(f"Local storage not writable: {exc}") from exc
