"""Sequential execution followed by independent evaluation and publication outputs."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess

from cachepol.contracts import validate_config
from cachepol.evidence import seal, verify
from cachepol.execution import REPO, environment, utc
from cachepol.storage import canonical_json, rooted, sha256_file, write_json
from measure.planning import expand


def configuration():
    value = json.loads((REPO/"measure/scenarios.json").read_text(encoding="utf-8"))
    validate_config(value)
    return value


def prepare_inputs(data_dir, *, offline=False, import_cache=None):
    from cachepol.workload import prepare
    if import_cache is not None:
        from cachepol.trace import SOURCES, SOURCE_DOCUMENTS, acquire_prefix
        for source in (*SOURCES.values(), *SOURCE_DOCUMENTS):
            acquire_prefix(source, data_dir, local_path=Path(import_cache)/"raw"/f"{source.trace_id}.prefix", offline=True)
    return prepare(configuration(), Path(data_dir), offline=offline)


def load_plan(data_dir, profile):
    index = json.loads((Path(data_dir)/"scenarios.json").read_text(encoding="utf-8"))
    descriptors = index["descriptors"]
    return expand(configuration(), descriptors, profile), {d["scenario_id"]: d for d in descriptors}


class DockerSetupError(RuntimeError):
    """Safe setup guidance suitable for CLI output."""


def postgres_up():
    if not (REPO/".env").exists():
        subprocess.run([os.sys.executable, "scripts/local_db.py", "init-env"], cwd=REPO, check=True, capture_output=True)
    for args, message in (
        (["info", "--format", "{{.ServerVersion}}"], "Docker Engine unavailable. Start Docker Desktop and check docker context show and docker info."),
        (["compose", "config", "--quiet"], "Compose configuration invalid. Check docker compose config --quiet and the local database settings."),
        (["compose", "up", "-d", "--wait", "postgres"], "PostgreSQL startup failed. Check the isolated project with docker compose ps and docker compose logs postgres."),
    ):
        try:
            subprocess.run(["docker", *args], cwd=REPO, check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError) as error:
            raise DockerSetupError(message) from error


def execute(data_dir, output, profile="core", *, offline=False, purpose="development"):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("output already exists; use a fresh experiment root; resume unsupported")
    prepare_inputs(Path(data_dir), offline=offline)
    plan, descriptors = load_plan(data_dir, profile)
    if purpose not in ("development", "pilot", "official"):
        raise ValueError("invalid run purpose")
    env = environment()
    if env["python"] != "3.12.5":
        raise ValueError("frozen runtime requires Python 3.12.5")
    if purpose == "official" and (env["code_worktree_dirty"] or profile not in ("core", "sim-only")):
        raise ValueError("official execution requires a clean candidate and complete scientific profile")
    plan_sha = hashlib.sha256(canonical_json(plan)).hexdigest()
    output.mkdir(parents=True)
    write_json(output/"manifests/experiment.json", dict(experiment_schema_version=1, purpose=purpose,
               started_utc=utc(), plan=plan, plan_sha256=plan_sha, machine_session_id=secrets.token_hex(16),
               environment=env, aggregation_status="deferred_until_raw_completion", resume="unsupported: new root required"))
    receipts = []
    try:
        db_ready = False
        for entry in plan["runs"]:
            scenario = descriptors[entry["scenario_id"]]
            if environment()["source_sha256"] != env["source_sha256"]:
                raise RuntimeError("source changed after immutable plan publication")
            if entry["layer"] == "sim":
                from cachepol.simulator import run
            else:
                if not db_ready:
                    postgres_up()
                    db_ready = True
                from cachepol.driver import run
            result = run(scenario, rooted(Path(data_dir), scenario["workload_path"]), entry["policy"], entry["repeat"], output)
            if result.get("status") != "ok":
                raise RuntimeError("runner reported failed or missing status; matrix cannot complete")
            relative = f"raw/{entry['layer']}/{entry['run_id']}.json"
            summary_path = rooted(output, relative)
            bundle = summary_path.with_suffix("")
            if not (bundle/"storage.json").exists(): seal(bundle)
            verify(bundle)
            receipt = dict(order=entry["order"], run_id=entry["run_id"], status=result["status"],
                           summary=relative, summary_sha256=sha256_file(summary_path),
                           storage_sha256=sha256_file(bundle/"storage.json"), ended_utc=utc())
            write_json(output/f"manifests/run_{entry['order']:03d}.json", receipt)
            receipts.append(receipt)
            print(json.dumps(dict(order=entry["order"], run_id=entry["run_id"], status=result["status"],
                                  requests=sum(p["request_count"] for p in result["phase_summaries"].values()),
                                  misses=sum(p["misses"] for p in result["phase_summaries"].values()),
                                  measured_wall_s=result["measured_wall_s"])), flush=True)
        if len(receipts) != plan["total_runs"]:
            raise RuntimeError("incomplete matrix")
        status = dict(status="ok", planned_runs=plan["total_runs"], executed_runs=len(receipts),
                      ended_utc=utc(), raw_execution_integrity="checked", scientific_verification="deferred_to_evaluation_receipt")
        write_json(output/"manifests/execution.json", status)
        from measure.verify import evaluate
        evaluation_profile = profile if purpose == "official" else "development"
        evaluated = evaluate(output, profile=evaluation_profile)
        import csv
        with (output/"summary.csv").open(encoding="utf-8", newline="") as stream:
            headline = [{k: row[k] for k in ("scenario_id", "policy", "metric", "unit", "n", "median", "minimum", "maximum")}
                        for row in csv.DictReader(stream) if row["scenario_id"] == "cluster052-db-c05-s25"
                        and row["metric"] == "db_select_attempts_per_1000"]
        return dict(status, evaluation=evaluated, headline_measurements=headline,
                    interpretation="Development observations only" if purpose != "official" else "Measurements for review; use claims ledger for provenance")
    except BaseException as error:
        write_json(output/"manifests/execution.failed.json", dict(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                   planned_runs=plan["total_runs"], executed_runs=len(receipts), error_type=type(error).__name__, ended_utc=utc(),
                   complete=False, resume="unsupported; preserve this root and choose a new one"))
        raise
