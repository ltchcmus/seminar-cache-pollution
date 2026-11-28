# F1.4 scientific QA report

Starting branch fix/rc1-qa-findings was clean and synchronized at 99b7bc076ee943a5f4cd387c87e81e5480e0fdfb. Both reviewer histories remain ancestors. The protected main is 1702241aaeb4f839ea8be7bf2d3b1bee9686c18d and RC1 is 132ccb00fdb5b8e23de74c6311f6d23aada715b0. Executed test/source tree is committed at 92417c1df2b919bfd4cb855c57bf7b7af5bf007a. Tests ran before the commit with equivalent file fingerprints. The final delivery records the subsequent documentation commit. Scientific production source and configuration compare unchanged.

## Independent scientific execution

**874 PASS in 763.83 seconds**, zero failures, errors or skips. The sole warning is the existing Starlette TestClient deprecation. The run includes 86 adapted independent reviewer cases, 15 additional five-repeat/sensitivity tests, 22 real service/PostgreSQL cases and four full 12k DB parity cases. The independent scripts first passed 86/86 in a separate targeted execution. See evidence/f1_4/full-junit.xml, full-pytest.txt and summary.json.

All 86 reviewer nodes were inspected and adapted with author attribution, and all passed. Supporting reference, demo and package verification scripts were inspected. The independent reference uses simple OrderedDict membership, byte accounting and LFU frequency/oldest tie-breaking. It imports no production policy or accounting helpers. Added fifteen owner fixtures test five-repeat statistics, recovery/censoring/provenance and predeclared favorable, unfavorable and neutral synthetic examples. Existing independent random policy tests include 150,000 generated iterations; the reviewer's twelve seeded cases add 6,000 operations. These operation counts are separate from pytest cases. [Test integration](INDEPENDENT_TEST_INTEGRATION.md) · [Mapping](evidence/f1_4/independent-test-mapping.json) · [Statistical report](STATISTICAL_ORACLE_REPORT.md)

The full F1.3 pilot is reused only after checking every file against its manifest and reviewing the matching source/config identity. It retains its original measurement identity. The independent replay consumes all four 60,000-request SIM streams and all four 12,000-request DB streams, 288,000 decisions total. It checks every hit/miss and closing logical state, counts, SQL flags and deltas, windows and recovery. Independently calculated pre-phase hot sets, retention and peaks agree with available evidence. The original 142 RC1 pilot files are protected by checksum checks.

The two pinned Twitter prefixes are 8,388,608 bytes each and match their declared SHA256. The independent parser matches eligible reads, distinct/singleton keys and timestamp inversions. It serializes the first 60k eligible reads of both clusters and first 12k of cluster052 in original source order. The separate workload oracle reconstructs nested scan replacement, fixed payload and complete CSV hashes. Byte-cost and rational capacity arithmetic match 26 descriptors. [Workload and fairness](WORKLOAD_FAIRNESS_REPORT.md)

## Statistical and evaluation scope

The handwritten oracle validates odd/even medians, Type 7 IQR, nearest rank with empty/tied/singleton values, missing values and five-repeat distributions. Effects are formed within matched repeats before aggregation. Percentage points and relative percentages have different units. Zero baselines preserve undefined relative change.

Recovery checks use corresponding zero-scan windows, integer hit thresholds, three consecutive qualifiers and the end of the third window. Five-repeat fixtures cover recovered, mixed and all-censored arrangements. Recovered-only medians exclude censored/missing values, while counts and source paths remain complete. Policy/repeat/control mismatches, self-controls and null outcomes retain their contract semantics. All recovery claim categories and paired claims retain both treatment and controls.

Every claim and all twenty plot mappings in the pilot were audited with independent raw/value checks and linked table rows. DB actual SQL is distinct from SIM modeled reads, and unavailable SIM timing/SQL fields remain null. Per-request monotonic durations, phase wall and throughput, successful-request nearest-rank latency and warmup exclusion agree. Plot input values and QA labels were checked programmatically. Two PNGs received visual inspection. [Claims/plots audit](CLAIMS_AND_PLOTS_AUDIT.md)

## Original matrix and defect disposition

All 39 original groups are represented with 325 ledger rows. Group statuses are {('P0', 'PASS_EXECUTED_F1_4'): 33, ('P1', 'PASS_EXECUTED_F1_4'): 4, ('P1', 'NOT_RUN'): 1, ('P2', 'NOT_COMPARABLE'): 1}. T35 is conditional NOT_RUN because only the Docker Desktop WSL appliance exists. T36 is optional NOT_COMPARABLE. All other required groups passed the executed or source-validated scoped checks.

Both previous publication failures pass. Existing raw and completed corruption checks run in the full suite, including semantic tampering with updated simple checksums. No new confirmed production scientific defect was found in this scope. The two owner test expectation mistakes and inaccessible older paper URL are documented in AI-LOG and the statistical/source reports. Neutral/unfavorable results are retained.

The full real suite runs actual PostgreSQL and HTTP with a new cachepol-f14-qa project on loopback port 55442. The source runtime and dependency lock are fixed. Existing technical regressions, including COPY rollback, pool lifecycle, cancellation and reset, are included in the current count. All original reviewer artifacts compare unchanged. [Scientific ledger](SCIENTIFIC_QA_LEDGER.csv) · [Limitations](SCIENTIFIC_LIMITATIONS.md)

## Source and publication gate

Primary-source README/license, PostgreSQL documentation, original TinyLFU and S3-FIFO institutional publication page were accessed. These support method interpretation and distinguish the project's bounded Two-hit from those algorithms. Exact URLs, access dates, version differences and failed retrieval are in [source validation](SOURCE_VALIDATION.md).

F1.4 changes tests/documentation only. It adds regression/audit storage and runtime but no measurement-output format or scientific data reduction. The prior 2.56 GB compressed raw, 5.76 GB full ZIP and 20/30 GB free-space budgets remain limited projections. Full regression includes an additional complete independent read of the pilot and therefore costs extra validation time. Research quality and complete evidence override storage/runtime convenience permanently. Every lossless optimization needs checksum, record-count, schema, numerical and reproducibility validation. Classroom limit remains UNKNOWN and must be resolved before F2. [Publication gate](PUBLICATION_FEASIBILITY.md)

Final verdict · **READY FOR F1.5.** Publication feasibility and Classroom capacity require final resolution before F2.

[F1.5 final validation and release acceptance](F1_5_FINAL_VALIDATION_PLAN.md)
