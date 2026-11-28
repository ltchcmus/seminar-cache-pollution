"""Execution and independent evaluation commands."""
import argparse
import json
from pathlib import Path
import sys
from measure.runner import DockerSetupError


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m measure")
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--data-dir", type=Path, default=Path("data"))
    prepare.add_argument("--offline", action="store_true")
    prepare.add_argument("--import-cache", type=Path)
    smoke = sub.add_parser("smoke")
    smoke.add_argument("--output", type=Path, required=True)
    smoke.add_argument("--sim-only", action="store_true")
    reproduce = sub.add_parser("reproduce")
    reproduce.add_argument("--profile", choices=("core", "sim-only", "development", "pilot", "pilot-paired"), default="core")
    reproduce.add_argument("--output", type=Path)
    reproduce.add_argument("--data-dir", type=Path, default=Path("data"))
    reproduce.add_argument("--offline", action="store_true")
    reproduce.add_argument("--dry-run", action="store_true")
    reproduce.add_argument("--purpose", choices=("development", "pilot", "official"), default="development")
    for name in ("aggregate", "verify", "plots"):
        p = sub.add_parser(name)
        p.add_argument("--results", type=Path, default=Path("results"))
        p.add_argument("--profile", choices=("core", "sim-only", "development"), default="core")
        if name == "verify":
            p.add_argument("--scope", choices=("raw", "completed", "official"), default="completed")
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            from measure.runner import prepare_inputs
            descriptors = prepare_inputs(args.data_dir, offline=args.offline, import_cache=args.import_cache)
            print(json.dumps(dict(status="ok", descriptors=len(descriptors), unique_workloads=len({d["workload_path"] for d in descriptors}))))
        elif args.command == "smoke":
            from measure.smoke import smoke as run
            print(json.dumps(run(args.output, sim_only=args.sim_only)))
        elif args.command == "reproduce":
            if args.dry_run:
                from measure.runner import load_plan
                plan, _ = load_plan(args.data_dir, args.profile)
                print(json.dumps(plan))  # no output root, replay, Docker, acquisition or completion marker
            else:
                if args.output is None: parser.error("reproduce execution requires --output")
                from measure.runner import execute
                print(json.dumps(execute(args.data_dir, args.output, args.profile, offline=args.offline, purpose=args.purpose)))
        else:
            from measure import verify
            if args.command == "verify":
                report = verify.run(args.results, profile=args.profile, scope=args.scope)
            else:
                verify.evaluate(args.results, profile=args.profile, include_tables=args.command == "aggregate")
                report = json.loads((args.results/"verification.json").read_text(encoding="utf-8"))
            print(json.dumps({k: report[k] for k in ("status", "profile", "declared_profile", "verified_runs", "expected_runs", "official_core_pass", "verification_scope")}))
        return 0
    except KeyboardInterrupt:
        print("Interrupted: evidence preserved; restart with a fresh output root.", file=sys.stderr)
        return 130
    except DockerSetupError as error:
        print(str(error), file=sys.stderr)
        return 1
    except Exception as error:
        # Exception type is enough for CLI status; details are structured raw evidence.
        print(f"Execution failed ({type(error).__name__}); preserve evidence and inspect the documented checks.", file=sys.stderr)
        return 1
