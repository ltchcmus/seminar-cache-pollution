"""Local S4 database setup only; no benchmark orchestration."""
import argparse
import csv
import json
from pathlib import Path
import secrets

from cachepol.contracts import validate_descriptor
from cachepol.db import Database, DBConfig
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init-env", "init", "seed", "prewarm", "health"))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    if args.action == "init-env":
        with Path(".env").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(f"CACHEPOL_DB_PASSWORD={secrets.token_hex(32)}\nCACHEPOL_DB_PORT=55434\n")
        print("Created ignored local development .env; password not printed.")
        return
    db = Database(DBConfig.from_env())
    try:
        db.open()
        if args.action == "init":
            db.initialize()
            result = dict(schema="items(key text PRIMARY KEY,payload bytea)", qa_extension="pg_stat_statements")
        elif args.action == "seed":
            items, receipts = seed_items(args.data_dir)
            result = dict(seed=db.seed(items), workloads=receipts)
        elif args.action == "prewarm":
            result = db.prewarm()
        else:
            result = dict(healthy=db.health())
        print(json.dumps(result, sort_keys=True))
    finally:
        db.close()


if __name__ == "__main__":
    main()
