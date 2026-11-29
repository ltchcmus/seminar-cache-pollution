"""Check a running dashboard's evidence API against its authoritative local files."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from dashboard.adapter import ROOT, read_json, within


def get(base, endpoint, **query):
    with urlopen(base + endpoint + "?" + urlencode(query), timeout=30) as response:
        return response.read()


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--url", default="http://127.0.0.1:8765")
    args.add_argument("--pilot", action="store_true", help="Also audit the latest completed dashboard pilot.")
    opt = args.parse_args()
    entries = json.loads(get(opt.url, "/api/bundles"))
    ref = next(row for row in entries if row["path"] == "data/s7-development/f15/final-pilot")
    root = within(ROOT, ref["path"])
    expected = read_json(ROOT / "docs/qa/evidence/f1_5/pilot-files.json")
    assert {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} == set(expected)
    for relative, receipt in expected.items():
        p = within(root, relative)
        assert p.stat().st_size == receipt["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == receipt["sha256"]
    export = "evaluation/summary.csv"
    downloaded = get(opt.url, "/api/evidence/download", id=ref["id"], file=export)
    assert downloaded == (root / export).read_bytes()
    with (root / export).open(encoding="utf8", newline="") as stream:
        medians = [r for r in csv.DictReader(stream) if r["layer"] == "db" and r["metric"] == "hit_rate"]
    response = json.loads(get(opt.url, "/api/evidence/table", id=ref["id"], file=export,
                              layer="db", metric="hit_rate", count=100))
    assert response["rows"] == medians
    first_log = next(p for p in sorted(expected) if p.endswith("/requests.jsonl.gz"))
    response = json.loads(get(opt.url, "/api/evidence/sample", id=ref["id"], file=first_log, offset=9, count=3))
    with gzip.open(root / first_log, "rt", encoding="utf8") as stream:
        rows = [json.loads(next(stream)) for _ in range(12)]
    assert response["rows"] == rows[9:12]
    for path in ("../../.env", "raw/../verification.json", ".git/config", "C:/Windows/win.ini"):
        try:
            get(opt.url, "/api/evidence/download", id=ref["id"], file=path)
        except HTTPError as e:
            assert e.code in (400, 404), e.code
        else:
            raise AssertionError("Unapproved file served")
    outcome = dict(f15_files_preserved=len(expected), chart_rows_equal=len(medians),
                   original_export_byte_identical=True, paginated_raw_records_equal=3, refused_paths=4)
    if opt.pilot:
        jobs = json.loads(get(opt.url, "/api/jobs"))
        job = next(j for j in jobs if j["operation"] == "pilot" and j["state"] == "passed")
        newer = within(ROOT, job["output"])
        manifest = read_json(newer / "manifests/experiment.json")
        release = read_json(ROOT / "docs/qa/RELEASE_MANIFEST.json")
        assert manifest["purpose"] == "pilot"
        assert manifest["environment"]["commit"] == release["measurement_commit"]
        assert not manifest["environment"]["code_worktree_dirty"]
        assert read_json(newer / "manifests/execution.json")["executed_runs"] == 8
        seeds = [read_json(p)["seed"] for p in newer.glob("raw/db/*/*/run_1/database_setup.json")]
        assert len(seeds) == 4 and all(s["total_rows"] == s["verified_rows"] == 6896 for s in seeds)
        receipt = read_json(newer / "manifests/evaluation.json")
        assert receipt["status"] == "evaluated" and receipt["figures"] == 40
        outcome["dashboard_pilot"] = dict(runs=8, rows=6896, sha=manifest["environment"]["commit"],
                                          project=job.get("project"), artifact_root=job["output"])
        cancelled = next(j for j in jobs if j["operation"] == "development" and j["state"] == "cancelled")
        partial = within(ROOT, cancelled["output"])
        assert read_json(partial / "manifests/execution.failed.json")["status"] == "interrupted"
        assert not (partial / "manifests/execution.json").exists()
        outcome["cancellation"] = dict(exit=cancelled["exit"], completed=cancelled["completed"],
                                       artifact_root=cancelled["output"])
    print(json.dumps(outcome, indent=2))


if __name__ == "__main__":
    main()
