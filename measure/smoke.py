"""Explicit fixture-only adapters; never fabricate a core scenario/run record."""
import asyncio
import csv
import hashlib
import json
from pathlib import Path

from cachepol.driver import _replay_db, http_client
from cachepol.evidence import seal, verify
from cachepol.execution import REPO, utc
from cachepol.payloads import payload_for_key
from cachepol.simulator import PHASES, FIELDS, _read_requests, _execute_replay
from cachepol.storage import write_json


def smoke(output, *, sim_only=False):
    output = Path(output)
    if output.exists(): raise FileExistsError("smoke needs a new output root")
    output.mkdir(parents=True)
    admin = None
    cases = []
    try:
        if not sim_only:
            from measure.runner import postgres_up
            from cachepol.db import Database, DBConfig
            from cachepol.hosting import local_service, statement_evidence
            postgres_up()
            admin = Database(DBConfig.from_env())
            admin.open()
            admin.initialize()
            admin.seed({k: payload_for_key(k) for k in "abxy"})
        for filename, budget, lengths in (("workload.csv", 2500, (2, 2, 2, 4)), ("counterexample.csv", 2200, (2, 2, 2, 2))):
            path = REPO/"tests/fixtures"/filename
            if filename == "counterexample.csv":
                # Explicit fixture adapter: frozen shared input has only seq/key/size.
                with path.open(encoding="utf-8", newline="") as stream:
                    tiny = list(csv.DictReader(stream))
                path = output/"counterexample-adapted.csv"
                with path.open("x", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
                    writer.writeheader()
                    for i, row in enumerate(tiny):
                        writer.writerow(dict(seq=i, phase=PHASES[i//2], key=row["key"], size_bytes=row["size_bytes"], is_scan=0, source_seq=i))
            scenario = dict(scenario_id="original" if budget == 2500 else "aabbaabb", budget_bytes=budget,
                            ghost_fraction=.1, ghost_reserve_bytes=budget//10, recovery_window=2, phase_lengths=dict(zip(PHASES, lengths, strict=True)),
                            workload_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            rows = _read_requests(path, scenario, fixture=True)
            for name in ("lru_all", "lru_twohit", "lfu_all"):
                folder = output/scenario["scenario_id"]/name
                simulated = _execute_replay(scenario, rows, name, 1, folder/"sim", fixture_only=True)
                seal(folder/"sim")
                case = dict(fixture=scenario["scenario_id"], policy=name, fixture_only=True,
                            simulated_misses=simulated["scientific"]["totals"]["all"]["misses"])
                if not sim_only:
                    with local_service() as (url, pid):
                        async def execute():
                            async with http_client(url) as client:
                                return await _replay_db(scenario, rows, name, 1, client, folder/"http",
                                                        lambda: statement_evidence(admin), fixture_only=True)
                        actual = asyncio.run(execute())
                    seal(folder/"http")
                    verify(folder/"http")
                    for phase in PHASES:
                        a, b = actual["phase_summaries"][phase], simulated["phase_summaries"][phase]
                        if any(a[k] != b[k] for k in ("hits", "misses", "admissions", "rejects", "peak_logical_bytes", "evicted_bytes", "ghost_evictions")):
                            raise ValueError("fixture HTTP/simulator parity failed")
                    case["actual_sql_reads"] = actual["metrics"]["totals"]["all"]["db_select_ok"]
                expected = (6 if name != "lfu_all" else 5) if budget == 2500 else (8 if name == "lru_twohit" else 2)
                if case["simulated_misses"] != expected:
                    raise ValueError("shared fixture expectation failed")
                cases.append(case)
        result = dict(purpose="fixture", fixture_only=True, mode="sim-only" if sim_only else "real-postgres-http", ended_utc=utc(), cases=cases, status="ok")
        write_json(output/"smoke.json", result)
        return result
    except BaseException as error:
        write_json(output/"smoke.failed.json", dict(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed", error_type=type(error).__name__))
        raise
    finally:
        if admin is not None: admin.close()
