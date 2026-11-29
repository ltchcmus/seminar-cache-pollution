"""Read the finished pilot's isolated PostgreSQL rows without altering them."""
import csv
import hashlib
import json
from pathlib import Path

import psycopg

from cachepol.db import DBConfig


def main():
    data = Path("data")
    descriptors = json.loads((data / "scenarios.json").read_bytes())["descriptors"]
    expected = set()
    for descriptor in descriptors:
        if descriptor["layer"] == "db":
            with (data / descriptor["workload_path"]).open(encoding="utf-8", newline="") as stream:
                expected.update(row["key"] for row in csv.DictReader(stream))
    assert len(expected) == 6896
    with psycopg.connect(DBConfig.from_env().conninfo()) as conn:
        version = conn.execute("SHOW server_version").fetchone()[0]
        assert version.startswith("16.15")
        rows, payload_bytes = conn.execute("SELECT count(*), sum(octet_length(payload)) FROM items").fetchone()
        actual = conn.execute("SELECT key, payload FROM items").fetchall()
    assert rows == len(actual) == len(expected) and payload_bytes == 1024 * rows
    assert {key for key, _ in actual} == expected
    assert all(bytes(payload) == hashlib.sha256(key.encode()).digest() * 32 for key, payload in actual)
    print(json.dumps(dict(server_version=version, rows=rows, payload_bytes=payload_bytes,
                          independently_verified_payloads=len(actual), workload_keys_match=True)))


if __name__ == "__main__":
    main()
