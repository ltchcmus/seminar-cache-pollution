"""S2 data-only entry point; not the planned measurement/reproduction CLI."""
import argparse
import json
from pathlib import Path

from cachepol.trace import SOURCES, acquire_prefix
from cachepol.workload import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--import-prefix", action="append", default=[], metavar="TRACE=PATH")
    args = parser.parse_args()
    for item in args.import_prefix:
        trace, separator, name = item.partition("=")
        if not separator or trace not in SOURCES:
            parser.error("import must be cluster052=PATH or cluster017=PATH")
        acquire_prefix(SOURCES[trace], args.data_dir, local_path=Path(name), offline=True)
    config = json.loads(Path("measure/scenarios.json").read_text(encoding="utf-8"))
    descriptors = prepare(config, args.data_dir, offline=args.offline)
    print(json.dumps({"descriptors": len(descriptors), "sim": sum(d["layer"] == "sim" for d in descriptors),
                      "db": sum(d["layer"] == "db" for d in descriptors),
                      "workload_files": len({d["workload_path"] for d in descriptors}),
                      "manifest": str(args.data_dir/"manifest.json")}, indent=2))


if __name__ == "__main__":
    main()
