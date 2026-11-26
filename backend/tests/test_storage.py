import hashlib
from pathlib import Path

import pytest

from app.storage import (
    InvalidKeyError,
    LocalStorage,
    ObjectExistsError,
    ObjectNotFoundError,
)


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "store")


def test_save_and_read_roundtrip(storage: LocalStorage) -> None:
    obj = storage.save(
        "sheets/s1/pages/0001/original.png", b"\x89PNG data", content_type="image/png"
    )
    assert obj.key == "sheets/s1/pages/0001/original.png"
    assert obj.size_bytes == 9
    assert obj.sha256 == hashlib.sha256(b"\x89PNG data").hexdigest()
    assert storage.read(obj.key) == b"\x89PNG data"
    assert storage.exists(obj.key)
    assert storage.size(obj.key) == 9


def test_existing_object_is_never_overwritten_by_default(storage: LocalStorage) -> None:
    storage.save("orig.png", b"original")
    with pytest.raises(ObjectExistsError):
        storage.save("orig.png", b"tampered")
    assert storage.read("orig.png") == b"original"


def test_explicit_overwrite(storage: LocalStorage) -> None:
    storage.save("derived.png", b"v1")
    storage.save("derived.png", b"v2", overwrite=True)
    assert storage.read("derived.png") == b"v2"


def test_no_temp_files_left_behind(storage: LocalStorage) -> None:
    storage.save("a/b.bin", b"x")
    with pytest.raises(ObjectExistsError):
        storage.save("a/b.bin", b"y")
    assert [p.name for p in (storage.root / "a").iterdir()] == ["b.bin"]


@pytest.mark.parametrize(
    "key",
    [
        "",
        "../escape.txt",
        "a/../../escape.txt",
        "/etc/passwd",
        "a//b",
        "./a",
        "a\\b",
        "C:/x",
        "a\x00b",
    ],
)
def test_unsafe_keys_are_rejected(storage: LocalStorage, key: str) -> None:
    with pytest.raises(InvalidKeyError):
        storage.save(key, b"x")


def test_missing_object(storage: LocalStorage) -> None:
    with pytest.raises(ObjectNotFoundError):
        storage.read("nope.bin")
    with pytest.raises(ObjectNotFoundError):
        storage.size("nope.bin")
    storage.delete("nope.bin")  # deleting a missing key is not an error


def test_delete_prefix_removes_everything_under_it(storage: LocalStorage) -> None:
    storage.save("sheets/s1/p1.png", b"1")
    storage.save("sheets/s1/variants/p1-clahe.png", b"2")
    storage.save("sheets/s2/p1.png", b"3")
    assert storage.delete_prefix("sheets/s1") == 2
    assert not storage.exists("sheets/s1/p1.png")
    assert storage.exists("sheets/s2/p1.png")
    assert storage.delete_prefix("sheets/missing") == 0


def test_healthcheck_leaves_no_files(storage: LocalStorage) -> None:
    storage.healthcheck()
    assert not any(p.is_file() for p in storage.root.rglob("*"))
