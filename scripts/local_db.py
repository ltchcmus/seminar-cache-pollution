"""Local S4 database setup only; no benchmark orchestration."""
import argparse
import json
from pathlib import Path
import secrets

from cachepol.db import Database, DBConfig
from cachepol.seeding import seed_items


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
