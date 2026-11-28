"""Shared S4 seed-input adapter, extracted unchanged for the S5 runner."""
import csv
import json

from cachepol.contracts import validate_descriptor
from cachepol.payloads import payload_for_key
from cachepol.storage import rooted, sha256_file


def seed_items(data_dir):
    index = json.loads((data_dir/"scenarios.json").read_text(encoding="utf-8"))
    items, receipts = {}, []
    for descriptor in index["descriptors"]:
        if descriptor["layer"] != "db":
            continue
        validate_descriptor(descriptor)
        path = rooted(data_dir, descriptor["workload_path"])
        if sha256_file(path) != descriptor["workload_sha256"]:
            raise ValueError("DB workload checksum mismatch")
        with path.open(encoding="utf-8", newline="") as stream:
            rows = csv.DictReader(stream)
            count = 0
            for count, row in enumerate(rows, 1):
                if row["seq"] != str(count-1) or row["size_bytes"] != "1024":
                    raise ValueError("invalid DB seed workload")
                items[row["key"]] = payload_for_key(row["key"])
            if count != sum(descriptor["phase_lengths"].values()):
                raise ValueError("DB workload count mismatch")
        receipts.append(dict(scenario_id=descriptor["scenario_id"], workload_sha256=descriptor["workload_sha256"], rows=count))
    if not receipts:
        raise ValueError("no DB descriptors")
    return items, receipts
