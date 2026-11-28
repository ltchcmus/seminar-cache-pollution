"""Sanitized environment/command evidence. Never dump Compose environment/DSN."""
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[2]
commands = [
    ["docker", "version", "--format", "{{.Server.Version}}"],
    ["docker", "compose", "version", "--short"],
    ["docker", "compose", "config", "--quiet"],
    ["docker", "image", "inspect", "postgres:16.15-alpine", "--format", "{{.Id}} {{json .RepoDigests}}"],
    ["docker", "inspect", "cachepol-s4-postgres-1", "--format", "{{.Config.Image}} {{.State.Health.Status}}"],
    ["docker", "port", "cachepol-s4-postgres-1", "5432/tcp"],
    ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "cachepol", "-d", "cachepol", "-Atc",
     "SELECT version(); SHOW server_encoding; SHOW shared_preload_libraries; SELECT count(*) FROM items;"],
    [".venv/Scripts/python.exe", "-m", "pip", "check"],
    ["git", "check-ignore", ".env"],
]
receipts = []
for argv in commands:
    result = subprocess.run(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    receipts.append(dict(argv=argv, exit_code=result.returncode, output=result.stdout))
    if result.returncode:
        raise RuntimeError(f"environment check failed: {argv[:3]}")
record = dict(python=platform.python_version(), platform=platform.platform(),
              versions={name: version(name) for name in ("fastapi", "uvicorn", "starlette", "httpx", "psycopg", "psycopg-binary", "psycopg-pool")},
              commands=receipts, credentials="ignored local .env, not printed", verdict="PASS")
(ROOT/"docs/s4/environment.json").write_bytes((json.dumps(record, indent=2)+"\n").encode("utf-8"))
print(json.dumps(record, indent=2))
