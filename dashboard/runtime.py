"""Own one dashboard session's frozen checkout, jobs and demo services."""
from collections import deque
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess as sp
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, build_opener, ProxyHandler

import psutil

from .adapter import ROOT, STAGING, POLICIES, keys, limit_int, read_json, within

PROFILES = {"pilot": ("pilot-paired", "pilot", 8), "development": ("development", "development", 2)}
OPERATIONS = {"prepare", "offline", "inputs", "dry-run", "smoke", "verify", *PROFILES}
CANCELLABLE = {"smoke", *PROFILES}
CLIENT = build_opener(ProxyHandler({}))


def source_fingerprint(checkout):
    files = (p for directory in ("src/cachepol", "measure") for p in (checkout / directory).glob("*.py"))
    source_map = {p.relative_to(checkout).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    canonical = (json.dumps(source_map, sort_keys=True, separators=(",", ":")) + "\n").encode()
    return hashlib.sha256(canonical).hexdigest()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def now():
    return datetime.now(timezone.utc).isoformat()


def check_official():
    for proc in psutil.process_iter(["cmdline"], ad_value=None):
        argv = proc.info["cmdline"] or []
        official = "--purpose=official" in argv or any(
            a == "--purpose" and b == "official" for a, b in zip(argv, argv[1:]))
        if "reproduce" in argv and official and "--dry-run" not in argv:
            raise ValueError("An official replay is active on this host. Use the dashboard after it finishes.")


class Runtime:
    def __init__(self):
        self.session = secrets.token_hex(6)
        self.root = STAGING / "dashboard-runtime"
        if within(ROOT, self.root.relative_to(ROOT).as_posix()) != self.root:
            raise ValueError("Unexpected runtime path.")
        self.work = self.root / self.session
        self.work.mkdir(parents=True, exist_ok=False)
        self.core = self.work / "core"
        self.data = self.work / "inputs"
        self.runs = within(self.root, "runs")
        self.logs = within(self.root, "logs")
        self.runs.mkdir(exist_ok=True)
        self.logs.mkdir(exist_ok=True)
        self.release = read_json(ROOT / "docs/qa/RELEASE_MANIFEST.json")
        self.project = f"cachepol-dash-{self.session}"
        self.db_port = free_port()
        self.port = free_port()
        self.password = secrets.token_hex(32)
        self.op_lock = threading.Lock()
        self.state_lock = threading.Lock()
        self.jobs = []
        self.service = None
        self.compose_owned = False
        self.active = None
        self.process = None

    def env(self):
        # Ignore user/project overrides for Compose project, Docker socket and research imports.
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("COMPOSE_", "CACHEPOL_", "CACHE_DASH_", "DOCKER_", "PYTHON"))}
        env.update(COMPOSE_PROJECT_NAME=self.project, CACHEPOL_DB_PORT=str(self.db_port),
                   CACHEPOL_DB_PASSWORD=self.password,
                   PYTHONPATH=os.pathsep.join(map(str, (self.core, self.core / "src"))),
                   PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        return env

    def ensure_core(self):
        if not self.core.exists():
            sp.run(["git", "worktree", "add", "--detach", str(self.core), self.release["measurement_commit"]],
                   cwd=ROOT, capture_output=True, check=True, timeout=60)
        sha = sp.check_output(["git", "rev-parse", "HEAD"], cwd=self.core, text=True).strip()
        status = sp.check_output(["git", "status", "--porcelain"], cwd=self.core)
        if sha != self.release["measurement_commit"] or status:
            raise ValueError("The dashboard core checkout must match the frozen release and be clean.")
        for rel, digest in self.release["sha256"].items():
            if hashlib.sha256((self.core / rel).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Frozen file mismatch: {rel}")
        if source_fingerprint(self.core) != self.release["source_fingerprint"]:
            raise ValueError("Frozen executable fingerprint mismatch.")
        if not (self.core / ".env").exists():
            self.core_command("scripts/local_db.py", "init-env")

    def core_command(self, *args):
        result = sp.run([sys.executable, *map(str, args)], cwd=self.core, env=self.env(),
                        capture_output=True, text=True, encoding="utf8", timeout=60)
        if result.returncode:
            raise ValueError(f"{args[0]} exited {result.returncode}. Check the input or demo database.")
        return result.stdout

    def compose(self, *args, env=None):
        env = self.env() if env is None else env
        return sp.run(["docker", "compose", "-f", str(self.core / "docker-compose.yml"), "-p",
                       env["COMPOSE_PROJECT_NAME"], *args],
                      cwd=self.core, env=env, capture_output=True, text=True, encoding="utf8",
                      check=True, timeout=90)

    def stop_owned(self):
        if self.service is not None:
            if self.service.poll() is None:
                self.service.terminate()
                self.service.wait(timeout=15)
            self.service = None
        if self.compose_owned:
            self.compose("stop", "postgres")
            self.compose_owned = False

    def status(self, probe=False):
        live = self.service is not None and self.service.poll() is None
        result = dict(python=sys.version.split()[0], postgres="not started", service=live, project=self.project,
                      release=self.release["tag"], sha=self.release["measurement_commit"], docker="unchecked")
        if probe:
            try:
                p = sp.run(["docker", "version", "--format", "{{.Server.Version}}"],
                           text=True, capture_output=True, timeout=6, env=self.env())
                result["docker"] = p.stdout.strip() if p.returncode == 0 else "unavailable"
            except (OSError, sp.TimeoutExpired):
                result["docker"] = "unavailable"
            if live:
                try:
                    health = self.http("/health")
                    result["postgres"] = "ready" if health["status"] == 200 else "unavailable"
                except OSError:
                    result["postgres"] = "unavailable"
        return result

    def http(self, path, data=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        if self.service is None or self.service.poll() is not None:
            raise ValueError("Start the dashboard-owned service first.")
        payload = json.dumps(data).encode() if data is not None else None
        req = Request(url, data=payload, headers={"Content-Type": "application/json"} if payload else {})
        t = time.perf_counter()
        try:
            response = CLIENT.open(req, timeout=10)
        except HTTPError as e:
            response = e
        with response:
            body = response.read(65536)
            headers = {k.lower(): v for k, v in response.headers.items()}
            return dict(url=url, method=req.get_method(), status=response.status,
                        elapsed_ms=(time.perf_counter()-t)*1000,
                        headers={k: v for k, v in headers.items() if k.startswith("x-") or k == "content-type"},
                        bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                        data=json.loads(body) if headers.get("content-type", "").startswith("application/json") else None)

    def live(self, action, body):
        if not self.op_lock.acquire(blocking=False):
            raise ValueError("A dashboard operation is in progress.")
        try:
            if action == "stop":
                self.stop_owned()
                return self.status(True)
            check_official()
            if action == "start":
                self.ensure_core()
                if self.service is not None and self.service.poll() is None:
                    raise ValueError("The demo is already running.")
                self.compose_owned = True
                try:
                    self.compose("up", "-d", "--wait", "postgres")
                    self.core_command("scripts/local_db.py", "init")
                    with (self.work / "service.log").open("ab") as log:
                        self.service = sp.Popen([sys.executable, "scripts/serve.py", "--port", str(self.port)],
                                                cwd=self.core, env=self.env(), stdout=log, stderr=sp.STDOUT)
                    for _ in range(60):
                        if self.service.poll() is not None:
                            raise ValueError("The demo API exited. Inspect the dashboard service log.")
                        try:
                            if self.http("/health")["status"] == 200:
                                return self.status(True)
                        except OSError:
                            pass
                        time.sleep(.15)
                    raise ValueError("The demo service did not become ready.")
                except Exception:
                    self.stop_owned()
                    raise
            if self.service is None or self.service.poll() is not None:
                raise ValueError("Start the dashboard-owned service first.")
            if action == "prepare":
                return json.loads(self.core_command("scripts/local_db.py", "init"))
            if action == "seed":
                code = ("from cachepol.db import Database, DBConfig; "
                        "from cachepol.payloads import payload_for_key; import json; "
                        "db=Database(DBConfig.from_env()); db.open(); "
                        "print(json.dumps(db.seed({k:payload_for_key(k) for k in ('a','b','x','y')}))); db.close()")
                return json.loads(self.core_command("-c", code))
            if action == "keys":
                code = ("from cachepol.db import Database, DBConfig; import json; "
                        "db=Database(DBConfig.from_env()); db.open(); "
                        "\nwith db.pool.connection() as c: "
                        "print(json.dumps([r[0] for r in c.execute('SELECT key FROM items ORDER BY key LIMIT 100')]));"
                        "\ndb.close()")
                return {"keys": json.loads(self.core_command("-c", code))}
            if action in {"stats", "health"}:
                return self.http("/" + action)
            if action == "reset":
                policy = body.get("policy")
                if policy not in POLICIES:
                    raise ValueError("Select an available policy.")
                return self.http("/reset", dict(policy_name=policy, budget_bytes=limit_int(body.get("budget"), 1, 1048576),
                                               profile="fixture"))
            if action in {"request", "one", "repeat"}:
                if action == "request":
                    seq = keys(body.get("sequence"), maximum=20)
                else:
                    seq = keys(body.get("key"), maximum=1)
                    if action == "repeat":
                        seq *= limit_int(body.get("count"), 1, 20)
                return dict(responses=[self.http("/items/" + quote(k, safe="")) for k in seq],
                            stats=self.http("/stats")["data"])
            raise ValueError("Unknown demo operation.")
        finally:
            self.op_lock.release()

    def command(self, kind, data, target):
        if kind in PROFILES:
            profile, purpose, _ = PROFILES[kind]
            return ["reproduce", "--profile", profile, "--purpose", purpose, "--offline",
                    "--data-dir", str(self.data), "--output", str(target)]
        if kind == "smoke":
            return ["smoke", "--output", str(target)]
        if kind == "dry-run":
            return ["reproduce", "--profile", "core", "--purpose", "official", "--dry-run", "--data-dir", str(ROOT / "data")]
        if kind == "verify":
            path, scope, profile = data
            if scope not in {"raw", "completed", "official"} or profile not in {"development", "core", "sim-only"}:
                raise ValueError("Choose a supported verification scope and profile.")
            return ["verify", "--results", str(path), "--scope", scope, "--profile", profile]
        if kind in {"prepare", "offline"}:
            args = ["prepare", "--data-dir", str(self.data)]
            if kind == "offline":
                args.append("--offline")
                if not (self.data / "scenarios.json").is_file():
                    args.extend(["--import-cache", str(ROOT / "data")])
            return args
        if kind == "inputs":
            return ["scripts/verify_prepared_data.py", "--data-dir", str(self.data),
                    "--output", str(target.with_suffix(".json"))]
        raise ValueError("Operation is unavailable. Official execution is outside the dashboard.")

    def submit(self, kind, data=None):
        if kind not in OPERATIONS:
            raise ValueError("Operation is unavailable. Official execution is outside the dashboard.")
        check_official()
        if not self.op_lock.acquire(blocking=False):
            raise ValueError("A dashboard operation is in progress.")
        if self.service is not None and self.service.poll() is None and kind in {"smoke", *PROFILES}:
            self.op_lock.release()
            raise ValueError("Stop the demo HTTP lab before running another DB experiment.")
        identifier = secrets.token_hex(8)
        target = self.runs / (kind + "-" + identifier)
        output = self.data if kind in {"offline", "prepare"} else (
            target.with_suffix(".json") if kind in {"inputs", "dry-run"} else data[0] if kind == "verify" else target)
        job = dict(id=identifier, operation=kind, started=now(), state="queued", exit=None, completed=0,
                   expected=PROFILES.get(kind, (None, None, None))[2],
                   output=output.relative_to(ROOT).as_posix(), logs=deque(maxlen=35), cancel_requested=False)
        with self.state_lock:
            self.jobs.insert(0, job)
            self.active = job
        threading.Thread(target=self.run_job, args=(job, kind, data, target), daemon=True).start()
        return identifier

    def clean_log(self, line):
        return line.replace(self.password, "[redacted]").replace(str(ROOT), "<project>")

    def run_job(self, job, kind, data, target):
        exit_code = 1
        job_env = None
        cleanup_error = False
        try:
            self.ensure_core()
            if kind in PROFILES and not (self.data / "scenarios.json").exists():
                self.core_command("-m", "measure", "prepare", "--data-dir", self.data,
                                  "--offline", "--import-cache", ROOT / "data")
            env = self.env()
            if kind in CANCELLABLE:
                env["CACHE_DASH_CANCEL_REQUEST"] = str(self.cancel_path(job["id"]))
            if kind in {"smoke", *PROFILES}:
                env.update(COMPOSE_PROJECT_NAME=f"{self.project}-{job['id'][:8]}",
                           CACHEPOL_DB_PORT=str(free_port()))
                job_env = env
                with self.state_lock:
                    job["project"] = env["COMPOSE_PROJECT_NAME"]
            args = self.command(kind, data, target)
            prefix = [] if kind == "inputs" else [str(ROOT / "dashboard/child.py")]
            options = {"creationflags": sp.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
            proc = sp.Popen([sys.executable, *prefix, *args], cwd=self.core, env=env, stdout=sp.PIPE,
                            stderr=sp.STDOUT, text=True, encoding="utf8", errors="replace", **options)
            with self.state_lock:
                self.process = proc
                job["state"] = "running"
            with proc.stdout, (self.logs / (job["id"] + ".txt")).open("w", encoding="utf8") as log:
                for raw in proc.stdout:
                    line = self.clean_log(raw).strip()
                    log.write(line + "\n")
                    with self.state_lock:
                        job["logs"].append(line[:4000])
                        try:
                            parsed = json.loads(line)
                            if isinstance(parsed, dict) and type(parsed.get("order")) is int and parsed.get("status") == "ok":
                                job["completed"] = max(job["completed"], parsed["order"] + 1)
                            if kind == "dry-run" and isinstance(parsed, dict) and isinstance(parsed.get("runs"), list):
                                target.with_suffix(".json").write_text(line + "\n", encoding="utf8")
                                job["plan"] = {k: parsed.get(k) for k in ("counts", "total_runs", "total_requests")}
                        except ValueError:
                            pass
            exit_code = proc.wait()
        except (OSError, ValueError, sp.SubprocessError) as e:
            with self.state_lock:
                job["logs"].append(self.clean_log(str(e))[:500])
        finally:
            if job_env is not None:
                try:
                    self.compose("stop", "postgres", env=job_env)
                except (OSError, sp.SubprocessError):
                    cleanup_error = True
                    with self.state_lock:
                        job["logs"].append("PostgreSQL stop failed. Stop only this job's displayed project.")
            with self.state_lock:
                job.update(exit=exit_code, ended=now(), state="cleanup warning" if cleanup_error else
                           "passed" if exit_code == 0 else "cancelled"
                           if exit_code == 130 and job["cancel_requested"] else "failed")
                self.active = self.process = None
                try:
                    receipt = self.logs / (job["id"] + ".json")
                    with receipt.open("x", encoding="utf8") as stream:
                        json.dump(dict(job, logs=list(job["logs"])), stream)
                except OSError:
                    job["logs"].append("Local job receipt could not be saved.")
            self.op_lock.release()

    def cancel(self, identifier):
        with self.state_lock:
            if not self.active or self.active["id"] != identifier or self.active["operation"] not in CANCELLABLE:
                raise ValueError("This operation cannot be cancelled.")
            if not self.process or self.process.poll() is not None or self.active["cancel_requested"]:
                raise ValueError("No cancellable process is running.")
            with self.cancel_path(identifier).open("x"):
                pass
            self.active["cancel_requested"] = True

    def cancel_path(self, identifier):
        return self.work / (identifier + ".cancel")

    def history(self):
        with self.state_lock:
            current = [dict(job, logs=list(job["logs"]),
                         cancellable=job["state"] == "running" and job["operation"] in CANCELLABLE
                         and not job["cancel_requested"]) for job in self.jobs[:30]]
        ids = {r["id"] for r in current}
        receipts = sorted(self.logs.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for file in receipts[:30]:
            if file.stem not in ids and not file.is_symlink():
                try:
                    row = read_json(file)
                    if row["id"] == file.stem:
                        current.append(dict(row, cancellable=False))
                except (ValueError, OSError, KeyError, TypeError):
                    continue
        return current[:30]
