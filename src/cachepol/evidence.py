"""Storage envelope v1 around unchanged v2 JSON/JSONL records; lossless only."""
from contextlib import contextmanager
import gzip
import hashlib
import json
from pathlib import Path

from cachepol.storage import canonical_json, sha256_file, write_json


@contextmanager
def jsonl_writer(path):
    with Path(path).open("xb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=1, mtime=0) as compressed:
            yield lambda value: compressed.write(canonical_json(value))


def inventory(path):
    """Read to EOF/CRC, stream hashes and validate complete JSONL boundaries."""
    path = Path(path)
    digest, size, records = hashlib.sha256(), 0, 0
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        for line in stream:
            digest.update(line)
            size += len(line)
            if path.name.endswith(".jsonl.gz"):
                if not line.endswith(b"\n"):
                    raise ValueError("truncated JSONL record")
                json.loads(line)
                records += 1
    return dict(stored_sha256=sha256_file(path), logical_sha256=digest.hexdigest(),
                stored_bytes=path.stat().st_size, logical_bytes=size,
                records=records if path.name.endswith(".jsonl.gz") else None)


def seal(folder):
    folder = Path(folder)
    entries = {p.name: inventory(p) for p in sorted(folder.iterdir()) if p.is_file() and p.name != "storage.json"}
    write_json(folder/"storage.json", dict(storage_version=1, scientific_schema_version=2,
                                         format="canonical UTF-8 JSON; gzip JSONL, level1, mtime0, no filename",
                                         files=entries))
    return entries


def verify(folder):
    folder = Path(folder)
    stored = json.loads((folder/"storage.json").read_text(encoding="utf-8"))
    if stored["storage_version"] != 1 or stored["scientific_schema_version"] != 2:
        raise ValueError("unsupported storage envelope")
    if set(stored["files"]) != {p.name for p in folder.iterdir() if p.is_file() and p.name != "storage.json"}:
        raise ValueError("unlisted or missing evidence artifact")
    for name, expected in stored["files"].items():
        if Path(name).name != name or inventory(folder/name) != expected:
            raise ValueError("stored/logical evidence integrity mismatch")
    return stored
