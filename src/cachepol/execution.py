"""Operational provenance/attempts, independent of cache and workload semantics."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import distributions
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

import psutil

from cachepol.storage import canonical_json, rooted, sha256_file, write_json

REPO = Path(__file__).resolve().parents[2]


def utc():
    return datetime.now(timezone.utc).isoformat()


def environment():
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO, text=True))
    sources = sorted([*(REPO/"src/cachepol").glob("*.py"), *(REPO/"measure").glob("*.py")])
    source_hashes = {p.relative_to(REPO).as_posix(): sha256_file(p) for p in sources}
    return dict(commit=commit, code_worktree_dirty=dirty, source_sha256=source_hashes,
                dependency_lock_sha256=sha256_file(REPO/"requirements.lock"),
                dependencies=dict(sorted((d.metadata["Name"], d.version) for d in distributions() if d.metadata["Name"])),
                python=platform.python_version(), platform=platform.platform(),
                machine=dict(architecture=platform.machine(), logical_cpus=os.cpu_count(), ram_bytes=psutil.virtual_memory().total),
                private_machine_identifiers="No hostname, MAC, serial, username or environment variables collected.")


def context(root, run_id):
    path = Path(root)/"manifests/experiment.json"
    if not path.exists():
        return dict(purpose="development", run_id=run_id, run_order=None)
    info = json.loads(path.read_text(encoding="utf-8"))
    if (info["experiment_schema_version"] != 1 or info["purpose"] not in ("development", "pilot", "official")
            or hashlib.sha256(canonical_json(info["plan"])).hexdigest() != info["plan_sha256"]):
        raise ValueError("invalid experiment metadata/plan integrity")
    actual = environment()
    if any(info["environment"][k] != actual[k] for k in ("commit", "source_sha256", "dependency_lock_sha256", "python")):
        raise ValueError("source/dependency identity differs from experiment manifest")
    if info["purpose"] == "official" and info["environment"]["code_worktree_dirty"]:
        raise ValueError("official candidate was not clean at experiment creation")
    positions = {row["run_id"]: row["order"] for row in info["plan"]["runs"]}
    if run_id not in positions:
        raise ValueError("run is absent from immutable experiment plan")
    return dict(purpose=info["purpose"], run_id=run_id, run_order=positions[run_id],
                experiment_plan_sha256=info["plan_sha256"], machine_session_id=info["machine_session_id"])


class Attempt:
    """Reserve once; preserve partial evidence on every ordinary failure/interrupt."""
    def __init__(self, root, layer, scenario_id, policy, repeat):
        self.root = Path(root).resolve()
        self.relative = f"raw/{layer}/{scenario_id}/{policy}"
        self.parent = rooted(self.root, self.relative)
        self.summary = self.parent/f"run_{repeat}.json"
        self.bundle = self.parent/f"run_{repeat}"
        self.failure = self.parent/f"run_{repeat}.failed.json"
        self.lock = self.parent/f".run_{repeat}.lock"
        self.repeat = repeat
        self.completed = False

    def __enter__(self):
        if self.root.exists() and not self.root.is_dir():
            raise NotADirectoryError("output root must be a directory")
        if self.summary.exists() or self.bundle.exists() or self.failure.exists():
            raise FileExistsError("attempt exists; choose a fresh experiment root, no implicit resume")
        self.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            if self.summary.exists() or self.bundle.exists() or self.failure.exists():
                raise FileExistsError("attempt published before reservation; no overwrite")
            self.folder = Path(tempfile.mkdtemp(prefix=f".run_{self.repeat}.", suffix=".partial", dir=self.parent))
        except BaseException:
            os.close(self.fd)
            self.lock.unlink()
            raise
        return self

    def complete(self, summary):
        os.rename(self.folder, self.bundle)
        self.folder = self.bundle
        write_json(self.summary, summary)
        self.completed = True

    def __exit__(self, kind, error, tb):
        try:
            if not self.completed:
                # No deletion or rewrite: partials remain readable, even after Ctrl+C.
                write_json(self.failure, dict(attempt_schema_version=1, status="interrupted" if kind and issubclass(kind, KeyboardInterrupt) else "failed",
                                             error_type=kind.__name__ if kind else "IncompleteAttempt", ended_utc=utc(),
                                             partial_path=self.folder.relative_to(self.root).as_posix(),
                                             completed_marker=False, restart="Use a new output root; automatic resume unsupported."))
        finally:
            os.close(self.fd)
            self.lock.unlink()
