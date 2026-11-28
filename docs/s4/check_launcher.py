"""Verify the documented launcher as an actual child process, then stop that PID."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time
from urllib.parse import quote

import httpx

from cachepol.storage import write_json

ROOT = Path(__file__).resolve().parents[2]
argv = [".venv/Scripts/python.exe", "scripts/serve.py", "--policy", "lru_all", "--budget", "360473",
        "--profile", "core", "--port", "18084"]
log = ROOT/"data/s4-development/launcher.txt"
with log.open("xb") as stream:
    process = subprocess.Popen(argv, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        with httpx.Client(base_url="http://127.0.0.1:18084", timeout=5, trust_env=False) as client:
            deadline = time.monotonic()+15
            while True:
                if process.poll() is not None:
                    raise RuntimeError("owned launcher exited; inspect ignored launcher.txt")
                try:
                    if client.get("/health").status_code == 200:
                        break
                except httpx.RequestError:
                    pass
                if time.monotonic() > deadline:
                    raise RuntimeError("launcher readiness timeout")
                threading.Event().wait(.05)
            with (ROOT/"data/workloads/cluster052-db-s25.csv").open(encoding="utf-8", newline="") as source:
                key = next(csv.DictReader(source))["key"]
            response = client.get("/items/"+quote(key, safe=""))
            digest = hashlib.sha256(key.encode()).digest()
            expected = digest*32
            assert response.status_code == 200 and response.content == expected
            assert response.headers["X-Cache"] == "MISS"
            stats = client.get("/stats").json()
            assert stats["active_requests"] == 0 and stats["requests"] == stats["db_select_ok"] == 1
            result = dict(argv=argv, pid=process.pid, health_status=200, item_status=200, payload_bytes=1024,
                          payload_sha256=hashlib.sha256(response.content).hexdigest(), active_before_stop=0,
                          stop="terminated only the owned child after all responses; graceful drain separately covered by tests",
                          evidence_class="DEVELOPMENT_ONLY", verdict="PASS")
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(10)
write_json(ROOT/"docs/s4/launcher.json", result)
print(json.dumps(result, indent=2))
