"""Bounded S4 QA evidence only: tiny parity cases and a fixed real-data subset."""
from collections import Counter
import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cachepol.db import Database, DBConfig
from cachepol.payloads import payload_for_key
from cachepol.service import ServiceConfig
from cachepol.storage import sha256_file, write_json
from scripts.local_db import seed_items
from tests.reference_policy import ReferencePolicy
from tests.service_support import running_http, sql_evidence
from tests.simulator_support import POLICIES, cross_check, fixture, read_json

PHASES = ("warmup", "pre", "scan", "post")


def check_case(label, name, budget, phases, admin, *, simulated=None, fixture_only=False):
    oracle = ReferencePolicy(name, budget)
    responses = []
    config = ServiceConfig(policy_name=name, budget_bytes=budget, profile="fixture" if fixture_only else "core")
    with running_http(config) as (client, runtime):
        assert client.get("/health").status_code == 200
        prewarm = client.post("/prewarm")
        assert prewarm.status_code == 200
        assert runtime.stats()["requests"] == runtime.stats()["db_select_attempts"] == 0
        before = sql_evidence(admin)
        for phase in PHASES:
            assert client.post("/phase", json=dict(phase=phase)).status_code == 200
            for row in phases[phase]:
                key = row["key"]
                expected_hit, value = oracle.lookup(key)
                if not expected_hit:
                    oracle.complete_miss(key, payload_for_key(key))
                request_before = sql_evidence(admin) if fixture_only else None
                response = client.get("/items/"+quote(key, safe=""))
                assert response.status_code == 200 and response.content == payload_for_key(key)
                hit = response.headers["X-Cache"] == "HIT"
                assert hit == expected_hit
                delta = sql_evidence(admin)["calls"]-request_before["calls"] if fixture_only else None
                if fixture_only:
                    assert delta == int(not hit)
                responses.append(dict(source_seq=row["seq"], phase=phase, key=key, hit=hit, status=200,
                                      payload_sha256=hashlib.sha256(response.content).hexdigest(),
                                      postgres_statement_calls_delta=delta,
                                      service_ms=float(response.headers["X-Service-Ms"]),
                                      db_query_ms=float(response.headers["X-DB-Query-Ms"]) if "X-DB-Query-Ms" in response.headers else None))
            stats = client.get("/stats").json()
            assert {k: stats[k] for k in oracle.snapshot()} == oracle.snapshot()
        finish = client.post("/phase", json=dict(phase="done"))
        assert finish.status_code == 200
        stats = client.get("/stats").json()
        after = sql_evidence(admin)
        assert after["calls"]-before["calls"] == stats["db_select_attempts"] == stats["db_select_ok"] == stats["misses"]
        assert stats["http_errors"] == stats["db_errors"] == 0
        if simulated:
            for phase in PHASES:
                actual, expected = stats["phase_history"][phase], simulated["phase_summaries"][phase]
                assert actual["policy_deltas"]["hits"] == expected["hits"]
                assert actual["policy_deltas"]["misses"] == expected["misses"]
                assert actual["peak_logical_bytes"] == expected["peak_logical_bytes"]
            assert stats["misses"] == simulated["scientific"]["totals"]["all"]["misses"]
        pre_keys = Counter(row["key"] for row in phases["pre"])
        hot = sorted(pre_keys, key=lambda k: (-pre_keys[k], k))[:max(1, (len(pre_keys)+99)//100)]
        presence = {phase: sorted(set(hot).intersection(stats["phase_history"][phase]["closing_snapshot"]["resident_keys"]))
                    for phase in ("pre", "scan", "post")}
        return dict(label=label, evidence_class="FIXTURE_ONLY" if fixture_only else "DEVELOPMENT_ONLY",
                    config=asdict(config), requests=len(responses), responses=responses,
                    prewarm=prewarm.json(), postgres_before=before, postgres_after=after,
                    independent_sql_calls=after["calls"]-before["calls"], final_stats=stats,
                    measured_select_ok=sum(stats["phase_history"][p]["database_deltas"]["db_select_ok"] for p in ("pre", "scan", "post")),
                    hot_keys=hot, hot_presence=presence, oracle="PASS", parity="PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--evidence-path", type=Path, required=True)
    args = parser.parse_args()
    if args.output_dir.exists() or args.evidence_path.exists():
        parser.error("select fresh evidence/output paths; preserve previous attempts")
    args.output_dir.mkdir(parents=True)
    db = Database(DBConfig.from_env())
    try:
        db.open()
        db.initialize()
        items, receipts = seed_items(ROOT/"data")
        seed = db.seed(items)
        db.seed({k: payload_for_key(k) for k in "abxy"})
        cases = []
        for label, budget, phases in (
                ("original", 2500, dict(warmup=list("aa"), pre=list("bb"), scan=list("xy"), post=list("abab"))),
                ("aabbaabb", 2200, dict(warmup=list("aa"), pre=list("bb"), scan=list("aa"), post=list("bb")))):
            for name in POLICIES:
                adapted = fixture(args.output_dir/label/name, phases, budget=budget, policy=name)
                cross_check(*adapted, name)
                rows = {p: [dict(seq=i, key=k) for i, k in enumerate(phases[p])] for p in PHASES}
                case = check_case(label, name, budget, rows, db, simulated=adapted[3], fixture_only=True)
                case["simulator_scientific"] = adapted[3]["scientific"]
                case["simulator_snapshots"] = read_json(adapted[2]/"snapshots.json")
                if label == "original":
                    assert adapted[0]["workload_sha256"] == sha256_file(ROOT/"tests/fixtures/workload.csv")
                cases.append(case)
                print(json.dumps(dict(case=label, policy=name, sql_calls=case["independent_sql_calls"], parity="PASS")), flush=True)
        index = read_json(ROOT/"data/scenarios.json")
        descriptor = next(d for d in index["descriptors"] if d["scenario_id"] == "cluster052-db-c05-s25")
        with (ROOT/"data"/descriptor["workload_path"]).open(encoding="utf-8", newline="") as stream:
            # Preselected first 32 requests of EACH phase; preserve original seq/key.
            phases = {p: [] for p in PHASES}
            for row in csv.DictReader(stream):
                if len(phases[row["phase"]]) < 32:
                    phases[row["phase"]].append(dict(seq=int(row["seq"]), key=row["key"]))
        for name in ("lru_all", "lru_twohit"):
            case = check_case("cluster052-db-c05-s25-first32-per-phase", name, descriptor["budget_bytes"], phases, db)
            assert case["requests"] == 128
            cases.append(case)
            print(json.dumps(dict(case=case["label"], policy=name, sql_calls=case["independent_sql_calls"], parity="PASS")), flush=True)
        with db.pool.connection() as conn:
            postgres = dict(version=conn.execute("SELECT version()").fetchone()[0],
                            rows=conn.execute("SELECT count(*) FROM items").fetchone()[0],
                            extension_version=conn.execute("SELECT extversion FROM pg_extension WHERE extname='pg_stat_statements'").fetchone()[0])
        result = dict(stage="S4", evidence_class="DEVELOPMENT_ONLY", official_runs=0,
                      commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                      dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
                      source_sha256={name: sha256_file(ROOT/"src/cachepol"/name) for name in ("db.py", "service.py", "policies.py", "payloads.py")},
                      compose_sha256=sha256_file(ROOT/"docker-compose.yml"), postgres=postgres,
                      seed=seed, seeded_workloads=receipts, selected_descriptor=descriptor,
                      selection="first 32 rows per original phase, fixed before outcomes; same B/content/prewarm/pool per policy",
                      cases=cases, verdict="PASS")
        write_json(args.evidence_path, result)
    finally:
        db.close()


if __name__ == "__main__":
    main()
