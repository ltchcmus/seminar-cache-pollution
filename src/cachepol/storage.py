"""Canonical bytes and immutable atomic publication for preparation artifacts."""
import hashlib
import json
import os
from pathlib import Path
import tempfile


def canonical_json(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":"))+"\n").encode("utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rooted(root: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("artifact path must be relative and inside data root")
    result = (root/path).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError("artifact path escapes data root")
    return result


def publish_temp(temporary: Path, target: Path) -> None:
    """Rename a validated temp under an exclusive per-target publication lock.

    All cooperating writers use the same lock; conflicting existing bytes are
    never replaced. Locks are held only for publication, not for network IO.
    """
    lock = target.with_name(target.name+".lock")
    descriptor = None
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        if target.exists():
            if target.stat().st_size != temporary.stat().st_size or sha256_file(target) != sha256_file(temporary):
                raise FileExistsError(f"conflicting immutable output: {target.name}")
        else:
            os.rename(temporary, target)
    finally:
        if descriptor is not None:
            os.close(descriptor)
            lock.unlink()
        temporary.unlink(missing_ok=True)


def write_atomic(target: Path, writer) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(prefix=".prepare-", suffix=".tmp", dir=target.parent)
    temporary = Path(name)
    try:
        with os.fdopen(handle, "wb") as stream:
            writer(stream)
            stream.flush()
            os.fsync(stream.fileno())
        digest = sha256_file(temporary)
        publish_temp(temporary, target)
        return digest
    finally:
        temporary.unlink(missing_ok=True)


def write_json(target: Path, value) -> str:
    return write_atomic(target, lambda stream: stream.write(canonical_json(value)))
