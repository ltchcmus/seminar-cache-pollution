# Project understanding

At fixed total logical cache capacity, the primary comparison measures how many PostgreSQL SELECT attempts a bounded two-hit admission policy incurs per 1,000 issued measured requests relative to admit-all LRU. The secondary questions concern initial misses, hot-set retention, recovery and end-to-end HTTP latency. LFU is supplementary and runs in simulation.

| Stage | Release code and contract | Independent evidence |
|---|---|---|
| Source acquisition and parsing | `src/cachepol/trace.py`, `docs/DATASET.md` | Pinned March 2020 Twitter cluster052 and cluster017 prefixes, 8 MiB each. Read complete rows in source order. Canonical size is the first positive GET/GETS size for each key across the verified prefix. See `tests/test_inputs.py`. |
| Workload preparation | `src/cachepol/workload.py`, `measure/scenarios.json`, frozen v2 schema | Separate layer-specific slices. Each workload retains the original order outside seeded scan replacements. Distinct original keys determine the budget. Source key byte lengths, fixed 1,024-byte payload, modeled metadata, reserve rounding and minimum capacity all affect comparisons. |
| Policy | `src/cachepol/policies.py`, `docs/POLICIES.md` | Admit-all touches on lookup hits. Bounded two-hit records the first completed miss in a key-only partition and admits on the second fitting completed miss while the marker survives. LFU evicts by resident frequency, then oldest access. The reference uses explicit membership, resident costs and separate ghost costs. |
| Replay | `src/cachepol/simulator.py`, `src/cachepol/service.py`, `src/cachepol/db.py`, `src/cachepol/driver.py` | The simulator and service share production policy code. Independent expected outcomes come from a separate implementation. HTTP status, returned bytes, actual PostgreSQL statement calls and client latency provide separate checks of the DB path. |
| Run identity | `measure/planning.py`, `measure/runner.py`, `src/cachepol/execution.py` | One seed, shared workload per pair, phase state retention, one repeat per pilot cell. Warmup changes cache state. Measured denominators use pre, scan and post. Dry enumeration covers 360 SIM and 20 DB runs. |
| Evaluation | `measure/reader.py`, `measure/statistics.py`, `measure/recovery.py`, `measure/aggregate.py`, `measure/plots.py`, `measure/verify.py` | A raw request links to its immutable workload, run, phase, policy and budget. Outcomes roll up to within-run percentiles, paired differences and repeat summaries. Recovery uses the first triple of corresponding qualifying control-relative windows. Claims, figures and table lineage are separately checked. |

## Interpretation and external validity

Two clusters are slices from one Twitter dataset. Each chronological prefix and the fixed-size transformation limit generalization. Control runs preserve the original key order. Scan-injected requests represent constructed one-time accesses. An unfavorable policy outcome is informative: the shared fixture and the 2,200-byte counterexample show how admission and the reserved ghost partition can change the result.

Logical bytes measure the frozen cost model. Process RSS includes allocator and runtime effects. Wall time and latency come from serial loopback replay on this host. One pilot repeat supplies no estimate of host-to-host variation. Repeated deterministic simulation counts are not independent samples of production traffic. Record checksums establish integrity relative to the captured bytes, without authenticating the machine. The S0–S7 reports supply historical context. Their reported PASS totals and pilot outcomes are distinct from this review.

## Primary-source checks performed 28 November 2026

The publisher documents the seven source columns, the March 2020 release, and the admission/eviction use case for clusters 52 and 17. Local checks verify both exact prefix digests and the license bytes. [Pinned Twitter README](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/README.md) · [Pinned license](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/LICENSE)

PostgreSQL documents the meaning of statement calls and grouping by database and query identity. The manual demo selects the current database and the parameterized item query. The connection settings and statement filters can be inspected in the test script. [PostgreSQL 16 statement statistics](https://www.postgresql.org/docs/16/pgstatstatements.html)

Compose documents project-name precedence. Both review projects set the environment variable, bind loopback and use distinct volumes and ports. [Docker Compose project names](https://docs.docker.com/compose/how-tos/project-name/)
