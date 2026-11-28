# Hậu's independent QA runbook

Start with CORE_HANDOFF and README on a new clone, venv, input acquisition and unique DB project/port/volume. Record resolved annotated tag SHA, branch/clean status, versions, lock/config/input hashes, available disk and all command exits. Test one application/benchmark at a time; the outage test intentionally stops this owned PostgreSQL.

```text
python -m pytest -q
python -m pytest -q tests/test_service_integration.py tests/test_benchmark_integration.py
python -m pytest -q tests/test_driver.py tests/test_cli.py tests/test_evaluation_integration.py
python -m pytest -q tests/test_aggregate.py tests/test_verify.py tests/test_plots.py
python -m measure smoke --output data/s7-development/independent-smoke-01
python -m measure reproduce --profile core --dry-run
python -m measure reproduce --profile pilot-paired --purpose pilot --offline --output data/s7-development/independent-pilot-01
python -m measure verify --results data/s7-development/independent-pilot-01 --profile development
```

Missing/corrupt evidence or default core verification of pilot must be nonzero. Never relabel pilot/fixture as official. Core dry-run requires380 runs,360SIM+20DB, five repeats. Fixture smoke original total/measured SELECTs: LRU6/5,Two-hit6/4,LFU5/4. Counterexample aabbaabb total SELECTs2/8/2. Fixture budgets are test overrides, not the real generator's minimum. Two-hit can be worse; preserve that outcome.

## Real API inspection

After prepare, owned DB init/seed/prewarm, run `python scripts/serve.py --policy lru_all --budget 360473 --profile core --port 18084`. In another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:18084/health
Invoke-RestMethod http://127.0.0.1:18084/stats
.venv/Scripts/python.exe -c "import httpx; from urllib.parse import quote; k='real:cluster052:q:q:1:8WTwl7huJeQ'; r=httpx.get('http://127.0.0.1:18084/items/'+quote(k,safe='')); print(r.status_code,len(r.content),r.headers.get('x-cache'))"
```

Use a key actually present in your prepared CSV if inspecting manually; the quoted example is the pinned first DB key. Inspect actual body1024B/digest, initial MISS versus subsequent hit, request/SQL deltas and memory accounting. No SQL on hit; each successful serial miss has one real SELECT, including first/second two-hit misses. Headers service/query times are distinct from end-to-end latency. Do not run manual demo traffic inside pilot/official windows. Stop the API before the suite/pilot; dedicated pilot project must contain the same workload union for both policies.

Check all raw requests, immutable workload hashes, total B360473DB, ghost reserve36047, Two-hit resident324426; SIM c05 B1466625. Warmup changes state but is excluded from measured totals:10000DB/50000SIM measured per run. Compare raw requests/counters, independent PG statement-call deltas, phase/reset/prewarm evidence, sampled RSS versus logical bytes, and window recovery. Run check_pilot_parity.py on full DB workloads; do not require HTTP latency parity. CPU/RSS and DB intra-phase peaks remain producer observations with stated limits.

## Bug record and retest

Use severity Critical/High/Medium/Low; candidate/tag SHA; exact command/options; expected versus actual; minimal reproducer; exit/count/error; source/raw path and hashes; environment/project/port (no password/DSN); impact on policies/paired conditions; whether raw is partial; status. Include actual logs. Do not repair/delete raw, change expectations/config or claim PASS from code reading alone. Công fixes root cause, supplies new immutable RC tag, then Hậu reruns relevant regression, full suite and affected pairs. Keep old tag/attempts.

Official measurement waits for independent QA/readiness. Use CORE_HANDOFF's official command on one designated idle host, all380 runs; preserve all attempts and output. Validate anonymous evidence access, final ZIP including.git and claimed raw, and latest Classroom/roster/rubric requirements. No final submission or independent signoff has been performed by Công's S7 automation.

### Docker startup diagnosis

If the reproduction CLI reports that the Engine is unavailable, start Docker Desktop and check `docker context show` and `docker info`. On Windows, inspect `wsl --status` and `wsl -l -v` if the Docker Desktop Linux Engine pipe is absent. Check `docker compose config --quiet` separately from startup. For a project that fails its health gate, inspect that project's `docker compose ps` and `docker compose logs postgres`. Preserve the failing attempt and use a new output directory. Capture diagnostics without publishing the resolved Compose environment.
