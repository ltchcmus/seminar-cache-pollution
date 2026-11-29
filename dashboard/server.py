"""Run with the existing locked interpreter: python -m dashboard.server."""
import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
from urllib.parse import parse_qs, quote, urlsplit

from .adapter import ROOT, STAGING, artifact, bundles, fixture, inventory, playground, read_json, sample, within
from .runtime import Runtime, check_official, source_fingerprint

STATIC = Path(__file__).with_name("web")
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8", ".png": "image/png", ".svg": "image/svg+xml"}
STATIC_FILES = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css"}


class DashboardServer(ThreadingHTTPServer):
    def __init__(self, port, runtime):
        self.runtime = runtime
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def headers_for(self, code, mime, size, disposition=None):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if disposition:
            self.send_header("Content-Disposition", disposition)
        self.end_headers()

    def json(self, data, code=200):
        # Escape HTML delimiters while preserving the decoded JSON values exactly.
        escaped = html.escape(json.dumps(data, ensure_ascii=True, allow_nan=False), quote=False)
        encoded = escaped.replace("&lt;", r"\u003c").replace("&gt;", r"\u003e").replace("&amp;", r"\u0026").encode()
        self.headers_for(code, "application/json; charset=utf-8", len(encoded))
        self.wfile.write(encoded)

    def send_file(self, file, inline=False):
        with file.open("rb") as stream:
            import os
            size = os.fstat(stream.fileno()).st_size
            mime = MIME.get(file.suffix, "application/octet-stream") if inline else "application/octet-stream"
            self.headers_for(200, mime, size, None if inline else "attachment; filename*=UTF-8''" + quote(file.name, safe=""))
            shutil.copyfileobj(stream, self.wfile, 65536)

    def route(self, post):
        rt = self.server.runtime
        if self.headers.get("Host") != self.server.host:
            raise PermissionError("Use the documented 127.0.0.1 dashboard address.")
        origin = self.headers.get("Origin")
        if origin is not None:
            parsed = urlsplit(origin)
            if (parsed.scheme != "http" or parsed.netloc != self.server.host or
                    parsed.path or parsed.query or parsed.fragment):
                raise PermissionError("Cross-origin requests are unavailable.")
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            raise PermissionError("Cross-site requests are unavailable.")
        url = urlsplit(self.path)
        q = parse_qs(url.query, max_num_fields=12)
        def arg(name, default=""):
            values = q.get(name, [default])
            if len(values) != 1:
                raise ValueError("Invalid query parameter.")
            return values[0]
        path = url.path
        if not post and path in STATIC_FILES:
            return self.send_file(STATIC / STATIC_FILES[path], True)
        if post:
            if self.headers.get_content_type() != "application/json":
                raise PermissionError("JSON is required.")
            size = int(self.headers.get("Content-Length", 0))
            if not 1 <= size <= 32768:
                raise ValueError("Invalid request body size.")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                raise ValueError("Expected an object.")
            if path == "/api/playground":
                return self.json(playground(body))
            if path == "/api/live":
                action = body.get("action")
                if not isinstance(action, str):
                    raise ValueError("Select a lab action.")
                return self.json(rt.status(True) if action == "check" else rt.live(action, body))
            if path == "/api/job":
                operation = body.get("operation")
                if not isinstance(operation, str):
                    raise ValueError("Select a job type.")
                data = None
                if operation == "verify":
                    row, base = self.bundle(body.get("bundle"))
                    scope = body.get("scope")
                    if not isinstance(scope, str):
                        raise ValueError("Select a verification scope.")
                    profile = "core" if scope == "official" or row["purpose"] == "official" else "development"
                    if scope != "official" and row.get("profile") == "sim-only" and row["purpose"] == "official":
                        profile = "sim-only"
                    data = (base, scope, profile)
                return self.json({"id": rt.submit(operation, data)}, 202)
            if path == "/api/cancel":
                rt.cancel(body.get("id"))
                return self.json({"requested": True}, 202)
            raise FileNotFoundError()
        if path == "/api/status":
            return self.json(rt.status(probe=arg("probe") == "1"))
        if path == "/api/preset":
            return self.json(fixture(arg("name")))
        if path == "/api/jobs":
            return self.json(rt.history())
        if path == "/api/job-log":
            ident = arg("id")
            matches = [j for j in rt.history() if j["id"] == ident]
            if not matches:
                raise FileNotFoundError()
            return self.send_file(within(rt.logs, ident + ".txt"))
        if path == "/api/job-artifact":
            row = next((j for j in rt.history() if j["id"] == arg("id")), None)
            if not row or row["operation"] not in {"dry-run", "inputs"}:
                raise FileNotFoundError()
            check_official()
            file = within(rt.runs, row["output"].split("/")[-1])
            return self.send_file(file)
        if path == "/api/bundles":
            check_official()
            return self.json(list(bundles(rt.root).values()))
        if path == "/api/dataset":
            check_official()
            data = rt.data if (rt.data / "scenarios.json").is_file() else ROOT / "data"
            idx = read_json(data / "scenarios.json")
            acq = read_json(data / "acquisition.json")
            audit = read_json(ROOT / "docs/qa/evidence/f2/inputs.json")
            return self.json(dict(descriptors=idx["descriptors"], audit=audit, acquisition=acq,
                                  input_root="dashboard workspace" if data == rt.data else "project data"))
        if path == "/api/workload":
            check_official()
            data = rt.data if (rt.data / "scenarios.json").is_file() else ROOT / "data"
            desc = next((v for v in read_json(data / "scenarios.json")["descriptors"] if v["scenario_id"] == arg("id")), None)
            if desc is None:
                raise ValueError("Choose an existing descriptor.")
            file = within(data, desc["workload_path"])
            if not file.is_file():
                raise ValueError("Prepare the pinned dataset to see workload rows.")
            return self.json(dict(descriptor=desc, rows=sample(file, self.offset(arg), 25)))
        if path.startswith("/api/evidence"):
            check_official()
            row, base = self.bundle(arg("id"))
            if path == "/api/evidence":
                files = inventory(base)
                recorded = base / "verification.json"
                if recorded.is_file():
                    try:
                        report = read_json(artifact(base, "verification.json"))
                        row = dict(row, recorded_verification=report.get("status"),
                                   recorded_verified_runs=report.get("verified_runs"))
                    except (ValueError, AttributeError, OSError):
                        row = dict(row, recorded_verification="Unreadable receipt")
                return self.json(dict(bundle=row, files=files))
            file = artifact(base, arg("file"))
            if path == "/api/evidence/download":
                return self.send_file(file, inline=arg("view") == "1" and file.suffix == ".png")
            if path == "/api/evidence/sample":
                return self.json(dict(rows=sample(file, self.offset(arg), self.count(arg)), path=arg("file")))
            if path == "/api/evidence/table":
                filters = {col: arg(col) for col in ("layer", "trace_id", "capacity_fraction", "scan_fraction",
                                                     "policy", "repeat", "phase", "metric", "statistic") if arg(col)}
                page = self.table(file, filters, self.offset(arg), self.count(arg))
                if file.name == "phase_windows.csv":
                    config = read_json(ROOT / "measure/scenarios.json")
                    for r in page["rows"]:
                        threshold = config.get(r.get("layer"), {}).get("recovery_threshold")
                        if threshold is not None and r.get("hit_rate") and r.get("control_hit_rate"):
                            r["qualifies"] = float(r["hit_rate"]) >= threshold * float(r["control_hit_rate"])
                        else:
                            r["qualifies"] = None
                return self.json(page)
        if path in ("/api/visualizations", "/api/visualizations/image"):
            check_official()
            from visualization.charts import build
            from visualization.evidence import load
            from visualization.render import image

            _, base = self.bundle(arg("id"))
            data, identity = load(base, full=False)
            selection = {name: arg(name) for name in
                         ("view", "layer", "trace", "metric", "capacity", "scan", "policy", "statistic", "repeat")
                         if arg(name)}
            chart = build(data, identity, **selection)
            if path == "/api/visualizations":
                return self.json(chart)
            fmt = arg("format", "png")
            preview = arg("preview") == "1"
            if preview and fmt != "png":
                raise ValueError("Chart previews use PNG.")
            encoded = image(chart, fmt, preview=preview)
            disposition = None if preview else f'attachment; filename="{chart["view"]}.{fmt}"'
            self.headers_for(200, MIME[f".{fmt}"], len(encoded), disposition)
            return self.wfile.write(encoded)
        raise FileNotFoundError()

    @staticmethod
    def offset(arg):
        value = int(arg("offset", "0"))
        if not 0 <= value <= 1000000:
            raise ValueError("Offset is out of range.")
        return value

    @staticmethod
    def count(arg):
        value = int(arg("count", "50"))
        if not 1 <= value <= 300:
            raise ValueError("Page size is out of range.")
        return value

    @staticmethod
    def table(file, filters, offset, count):
        if file.suffix != ".csv":
            raise ValueError("Select a CSV scientific table.")
        import csv
        from itertools import islice
        with file.open(newline="", encoding="utf-8-sig") as stream:
            table = csv.DictReader(stream)
            rows = (r for r in table if all(r.get(k) == v for k, v in filters.items()))
            page = list(islice(rows, offset, offset+count+1))
        return dict(rows=page[:count], offset=offset, more=len(page)>count)

    def bundle(self, ident):
        if not isinstance(ident, str):
            raise ValueError("Select an available evidence bundle.")
        row = bundles(self.server.runtime.root).get(ident)
        if not row:
            raise ValueError("Select an available evidence bundle.")
        return row, within(ROOT, row["path"])

    def respond(self, post):
        try:
            self.route(post)
        except PermissionError as e:
            self.json({"error": str(e)}, 403)
        except FileNotFoundError:
            self.json({"error": "Resource is unavailable."}, 404)
        except (ValueError, UnicodeError) as e:
            self.json({"error": str(e)[:500]}, 400)
        except subprocess.CalledProcessError as e:
            raw = e.stderr or ""
            if isinstance(raw, bytes):
                raw = raw.decode("utf8", errors="replace")
            detail = self.server.runtime.clean_log(raw).strip().splitlines()
            self.json({"error": f"Command exited {e.returncode}. " + (detail[-1][:300] if detail else "Check Docker and input readiness.")}, 503)
        except (ConnectionError, BrokenPipeError):
            pass
        except Exception as e:
            self.json({"error": f"Operation failed: {type(e).__name__}. Inspect the session logs."}, 500)

    def do_GET(self):
        self.respond(False)

    def do_POST(self):
        self.respond(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    from cachepol import policies
    release = read_json(ROOT / "docs/qa/RELEASE_MANIFEST.json")
    if (Path(policies.__file__).resolve() != ROOT / "src/cachepol/policies.py"
            or source_fingerprint(ROOT) != release["source_fingerprint"]):
        parser.error("Use the repository's locked editable environment and matching frozen production source.")
    runtime = Runtime()
    with DashboardServer(args.port, runtime) as server:
        print(f"Cache Pollution Lab: http://{server.host}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if runtime.active and runtime.active["operation"] in {"smoke", "development", "pilot"}:
                try:
                    runtime.cancel(runtime.active["id"])
                except (ValueError, OSError):
                    pass
            if runtime.op_lock.acquire(timeout=20):
                try:
                    runtime.stop_owned()
                finally:
                    runtime.op_lock.release()
            else:
                project = (runtime.active or {}).get("project", runtime.project)
                print(f"Dashboard project may still be running: {project}. Inspect its logs before stopping it.")


if __name__ == "__main__":
    main()
