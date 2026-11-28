# Execution and scientific checks

## Baseline and independent cases

The Windows suite ran from the detached release after input preparation with actual Docker PostgreSQL. Pytest reported **692 passed, 159 warnings in 1488.23s (0:24:48)**. Of 159 warnings, 158 concern pytest record_property under the JUnit xunit2 output requested for this review; one concerns the upstream Starlette test client. Module counts for files named integration were test_benchmark_integration 4, test_evaluation_integration 2, test_release_integration 2, test_service_integration 22, test_simulator_integration 50. Other passing unit tests include mock-based service tests, which were counted separately from the real service/DB evidence. `evidence/suite.xml` identifies every existing node. The separate live demo made six requests. Expected SQL deltas were 1,0,0 for LRU and 1,1,0 for two-hit. Body digest, length, header and status were asserted per request.

There were **86 distinct new automated cases**. The final dispositions are 84 PASS and 2 FAIL. The historical and fresh executions of identical tests count once. The 39 matrix rows and 6,000 seeded operations are separate from case counts. The 27 parametrized negative cases in the upstream verifier suite also remain part of the baseline count. Earlier harness failures and repeated checks are preserved in the evidence index.

## Inputs and fairness

Across the exact 8 MiB prefixes, cluster052 contained 178,423 eligible reads, 64,825 distinct keys, 39,590 singletons and 26 read timestamp inversions. Cluster017 contained 226,790 eligible reads, 41,293 distinct keys, 23,811 singletons and three inversions. Independent CSV serialization matched all three normalized slices and ten generated workloads. All 26 descriptors agreed with independently computed effective budgets. The Linux offline rebuild matched Windows byte-for-byte.

All policies read identical workload bytes within their pair. The pilot DB total budget was 360,473 bytes, including a 36,047-byte ghost reserve for two-hit. Each policy began empty after the same 6,896-key seed and identical prewarm content. Client configuration recorded concurrency one, no retries, redirects disabled and one connection. Every request was accounted for. Programmatic checks cover the actual HTTP configuration and per-phase PostgreSQL statement deltas. The source audit traced the serial request loop to a single parameterized SELECT on a completed real miss.

## Bounded pilot observations

The fresh pilot took 515.83 seconds for execution and its built-in evaluation. Each DB cell had 10,000 measured requests and 2,000 warmup requests. Each SIM cell had 50,000 measured and 10,000 warmup requests. Positive differences below mean more backend reads for two-hit. DB rows use actual successful SELECTs; SIM rows use modeled reads. These are functional QA observations at one capacity and repeat.

| Layer | Scan fraction | LRU measured reads | Two-hit measured reads | Two-hit minus LRU |
|---|---:|---:|---:|---:|
| DB | 0 | 7,380 | 7,681 | +301 |
| DB | 0.25 | 7,588 | 7,821 | +233 |
| SIM | 0 | 30,696 | 34,077 | +3,381 |
| SIM | 0.25 | 32,095 | 34,907 | +2,812 |

The independent replay matched every hit bit, reconstructed closing resident/ghost sets and expected logical peaks, and checked hot-set membership and retention from the pre-period. Timings use successful measured HTTP requests, nearest-rank per run and the sum of measured phase wall intervals. The independent window calculation compares integer counts and finds the first triple satisfying the 95% boundary. Statistical unit fixtures cover Type 7 interpolation, missing values, signed paired changes, repeat medians, zero baselines and censoring. Fresh pilot results and raw digests are indexed in `11_ARTIFACT_INDEX.md`.

## Matrix dispositions

The rows prefixed `M-` in `03_TEST_LEDGER.csv` list expected checks, actual observations, disposition and evidence for all T01–T39. The remaining rows identify individual pytest nodes, process exit, duration, source and evidence. T30 and T31 failed one required aspect each. T36 was optional and unexecuted.
