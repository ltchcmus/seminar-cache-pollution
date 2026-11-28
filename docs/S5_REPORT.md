# S5 — benchmark execution and reproduction CLI

2026-11-28, Asia/Saigon. Công's developer verification; all replay evidence is FIXTURE/DEVELOPMENT ONLY. No official matrix, independent Hậu QA or S6 scientific analysis performed.

## 1. Starting/final SHA

Start `79395718399a4a2d7890fa07881b3a5ae56c4084`, matching origin/feat/research-core after fetch, clean starting tree. Branch feat/research-core; local/remote main `70fa2f0452de932a786d9eeeb71fe71dceb4acbf`. Baseline **579 passed,1 warning in89.28s**, exit0. No preexisting work overwritten. Final SHA is the commit introducing this report: `git log -1 --format=%H -- docs/S5_REPORT.md`; a commit cannot embed its own SHA. Literal final local/remote SHA and publication status are in final handoff. Repository: https://github.com/ltchcmus/seminar-cache-pollution.

## 2. Files created/changed

Added `src/cachepol/{driver.py,evidence.py,execution.py,hosting.py,seeding.py}`, `measure/{__main__.py,cli.py,planning.py,runner.py,smoke.py}`, `tests/{test_driver.py,test_cli.py,test_benchmark_integration.py}`, docs/BENCHMARK.md, this report and compact docs/s5 command/JUnit/plan/parity/storage/runtime/security evidence/helpers. Updated measure/__init__.py, simulator.py (operational context/storage/failure handling and explicit private DB-layer validation), scripts/local_db.py (re-export extracted seed adapter), README, AI-LOG and .gitignore. No dependency addition, S1 policy/service/DB/parser/generator rewrite or scientific configuration/schema edit.

All prior test/fixture bytes retained. Review verifies41 protected baseline files, five unchanged S3 scientific helper ASTs and AST-identical S4 seed function extraction. Seven normative frozen document/config/schema hashes unchanged. README's explicitly requested operational commands/status update preserves scientific intro/comparison; historical freeze inventory not rewritten.

## 3. HTTP driver interface

```python
cachepol.driver.run(scenario: dict, workload_path: Path,
                   policy_name: str, repeat: int, output_dir: Path) -> dict
```

Uses real AsyncHTTPX and owned single-worker loopback service process, actual PostgreSQL and unchanged S1 factory. Full DB descriptor/CSV/hash/provenance validation before replay; exactly one outstanding workload request, fixed persistent HTTP configuration, no redirects/retries/coalescing/delay. Reuses S3 validation rather than duplicating workload/cache logic. Returns frozen v2 summary only after successful full replay and integrity audit. Failed/interrupted attempts preserve partial evidence and raise, without a fabricated completed summary.

## 4. Actual CLI

Implemented `prepare`, `smoke [--sim-only]`, `reproduce --profile core|sim-only|development|pilot`, `--dry-run`, explicit output/data/purpose/offline/cache-import options. Default purpose development; official requires clean candidate/complete scientific profile. Actual subprocess checks: default prepare; clean offline import/prepare; reuse; corrupted prefix rejection; core dry-run; actual PostgreSQL smoke; small development execution. Full380-run execution capability is implemented but **not executed** in S5.

`aggregate`, `verify`, `plots` explicitly return3/not-implemented-until-S6; no placeholder PASS/table/plot. No automatic resume. Existing output directories/attempt IDs reject; choose a new root and preserve old evidence. CLI failure returns1, argument errors2, Ctrl+C130. Full commands/stdout/status are under docs/s5 and BENCHMARK.md.

## 5. Lifecycle

Validate S2 descriptor/effective B/full CSV and seed-input union; verify PG health/content/payloads; start new owned API process per independent run; reset selected policy/counters; deterministic S4 full-table prewarm; verify empty cache/config/generation after prewarm. Replay four phases unchanged; compare client/service/PG boundary counters, capture memory/hot/window evidence; drain/stop own service; round-trip audit/completion publication. Parent admin queries and startup/health/seed/prewarm/controls are untimed and excluded from workload counters. Same6896-key union, fixed pool2, PG16.15 and identical prewarm/content across policies. No volume/OS-cache deletion.

## 6. Timing/accounting boundaries

Monotonic perf_counter_ns immediately before request dispatch; terminal time after full body/integrity/response processing, before JSON/disk. S0.1's frozen content-processing boundary controls the S5 prompt's shorter “after body” wording. Scheduled=start in serial, HTTP roundtrip=end-start; server/query headers separate. HTTP component limits3/10/10/3 seconds (connect/read/write/pool), total asyncio deadline10s; no inactivity-timeout-as-total-deadline assumption. Failed/time-out requests retain actual status or null/reason, outcome error codes and issued/planned counts; no retries or discarded prefix. Timeout count remains exactly reconstructible from lossless outcome error codes, including the terminal timeout; unknown unissued outcomes are not imputed.

Each phase starts at first dispatch and ends at its last terminal completion. Earlier in-window logging is included in phase wall; final logging/admin controls excluded. Warmup state/counters retained, measured totals pre+scan+post only. Phase percentiles nearest-rank successful content-valid responses; raw timestamps/float representations not rounded for storage. API CPU user+system delta and sampled RSS distinguish actual process from logical cache; unavailable PG CPU/per-request policy CPU is null+reason. Full raw workload wall is separate from measured duration/throughput denominator.

## 7. Matrix counts

Core dry-run: **360 SIM/21.6M requests +20 DB/240000 HTTP requests =380 runs/21.84M requests**, five repeats per condition/policy, unique identities/no omissions. SIM two traces×three capacities×four fractions×three policies; DB primary medium/two fractions/LRU+two-hit only. LFU tiny DB fixture QA is not a DB core condition. Separate development profile2 full-length runs and pilot profile7 runs do not shrink core; pilot was not executed.

## 8. Deterministic paired order

Sorted condition index, local Random(20261127), SIM then DB, repeat blocks, shuffled conditions, adjacent randomized LRU/two-hit pair, supplementary LFU after SIM pair. Same workload checksum/B/payload/load/config/machine session per pair. Plan independent of index order/global RNG/outcomes, persisted with SHA before replay; receipts record actual order. One invocation is sequential, no overlapping timed SIM/DB runs. Run only one invocation on an otherwise idle benchmark host; source/environment/candidate freeze remains S7. Complete actual380-entry order: docs/s5/plan.json.

## 9. Full12000-request simulator–HTTP parity

Four development cases, each12000 requests/10000 measured, exactly frozen DB conditions. Same S3 replay primitive with an explicitly labeled DB-length model adapter, not a fabricated public SIM descriptor. Every request HIT/MISS/key/seq matched; real body integrity, phase counts/bytes/admissions/reject reasons/evictions/peaks/full snapshots/hot retention and all30 post200 windows matched. Actual SQL attempts/successes equal modeled misses for successful requests, with independent PostgreSQL-side **phase** deltas. Recovery remains pending/nullS6.

| DB scan | Policy | All modeled misses =actual SELECTs | Measured SELECTs |
|---|---|---:|---:|
| 0% | lru_all | 8916 | 7380 |
| 25% | lru_all | 9124 | 7588 |
| 0% | lru_twohit | 9312 | 7681 |
| 25% | lru_twohit | 9452 | 7821 |

These are parity/accounting observations, not headline findings. Final-source compressed raw remains in ignored data/s5-development/pytest-parity-ba8da390d646; compact source paths, request-sequence digests, raw hashes, SQL IDs/text/calls/rows and timings are in docs/s5/parity.json/JUnit. Earlier pre-guard parity roots/evidence remain separate. No request downsampling.

## 10. Real PostgreSQL integration and CLI execution

Four new mandatory full-DB parity tests plus all22 existing S4 real integration tests ran without skipping/fallback. Actual PG16.15; owned service process restarts/reset/prewarm per run. Actual CLI real smoke checks original10-request fixture: LRU6/5, two-hit6/4, independent LFU5/4 all/measured reads. Aabbaabb B2200 gives2/8/2 total reads, matching S3; no generator minimum. Fixture adapters explicitly fixture_only=true with no raw research root.

Actual `reproduce --profile development --purpose development --offline` executes one60000-request primary c05/s25 SIM LRU and one12000-request corresponding DB LRU, not an official block. Both statusok, immutable plan/receipts/storage valid. Initial pre-guard CLI72.5733s including preparation/audits is retained; final post-guard execution-02 took66.8641s after plan publication (UTC receipts), plus preparation. Printed misses38217 SIM and9124 DB; these have different layer budgets/lengths and are not compared as equal workloads. Scientific verification remains pendingS6.

## 11. Failure/overwrite/interrupt evidence

Unit coverage: timeout/never-returning transport total deadline, network failure, non200, wrong body/header/timing, interruption, ordered serial dispatch, warmup/phase clocks, invalid descriptor/checksum/policy/repeat/B before DB/output. Terminal failed record/outcome/progress retained; no next dispatch/retry. Exclusive reservation protects completed/failed IDs, rejects races after locking and never removes a winner. Publication failure preserves promoted raw bundle. KeyboardInterrupt preserves partials/status; experiment failure retains planned/executed counts and never marks an incomplete matrix complete. Hard-kill partials/truncated gzip reject integrity; no implicit repair/resume or cross-machine/source merging.

Corrupted imported prefix CLI exits1; direct verification confirms `raw prefix SHA256 mismatch for cluster052`. S6 aggregate/verify exit3 deliberately. Initial failed fixture adapters and raw roots are preserved (section18); no failed attempt silently relabeled successful.

## 12. Manifests/provenance

Frozen v2 run/request/phase/snapshot fields unchanged. Full scenario includes trace/layer/seed/workload/config/B/profile; system metadata and linked experiment/receipts record purpose, actual commit/dirty state/source+lock/dependency hashes, Python/software/PG versions, OS/CPU/RAM, opaque random machine session, run order/start/end and raw hashes. No hostname/MAC/serial, password, DSN or environment dump in run manifests. Current precommit runs honestly record S4 HEAD with dirty S5 source hashes, verified against final source by review; they do not pretend to use a future clean commit.

Paths: `ROOT/manifests/{experiment,run_000,execution}.json`; `ROOT/raw/db/SCENARIO/POLICY/run_1.json` and sibling run_1/{requests.jsonl.gz,outcomes.jsonl.gz,snapshots.json,service_boundaries.json,sql.json,lifecycle.json,database_setup.json,metrics.json,windows.json,storage.json}. Failed attempt markers are operational version1 outside closed frozen successful run records. Complete source/output layout and draft Hậu runbook in BENCHMARK.md.

## 13. Raw integrity

Canonical UTF-8/LF JSON, lossless gzip level1/mtime0/no filename. Separate per-request outcome sidecar stores expected size/SHA, actual payload SHA, integrity/success/error codes without adding forbidden properties to frozen request rows. Sidecar storage_version1 contains stored SHA, exact decompressed logical SHA/length and record count for each artifact. Streaming EOF/CRC/JSONL checks detect corruption/truncation/missing/unlisted data. Run receipt hashes root summary and storage manifest; authoritative summary published last. All48000 parity request records validate frozen schema; every body/outcome successful and each stored/logical round-trip matches. This is execution/storage integrity, not S6 final scientific verification.

## 14. Compression feasibility/results

Frozen v2 already permits compressed logs; storage-only envelope1 is explicit, compatible and needs no scientific version bump. Legacy scientific records are not rewritten/migrated silently. **Prompt correction: S3's~2.47GB estimate was already gzip stored, not uncompressed raw.** Actual fixed S3/S5 samples:

| Sample | Logical bytes | Gzip bytes | Logical/stored ratio | Recompress pipeline s /decompress+hash s |
|---|---:|---:|---:|---:|
| S3 requests60000 | 93375431 | 1597938 | 58.43 | .3003 /.1805 |
| S3 events60000 | 38024456 | 4688007 | 8.11 | .2770 /.1120 |
| S5 requests12000 | 5447080 | 706205 | 7.71 | .0421 /.0209 |
| S5 outcomes12000 | 3530890 | 552843 | 6.39 | .0293 /.0173 |

Pipeline time includes reading/decompressing original gzip plus recompression; not mislabeled pure compression. Exact logical SHA and record counts match; no rounded latency/content loss. ZIP_STORED/ZIP64-enabled test7545475B versus7544993B member bytes, .0208s; CRC and exact stored member hashes round-trip. Already-gzipped evidence gains essentially no ZIP size reduction. Detailed final-source hashes/durations in docs/s5/storage.json; initial storage_631.json is separately retained. Corrupted/invalid/truncated compression unit tests reject.

## 15. Runtime estimates for Hậu

Final-source four public DB operations58.97–63.15s, including seed/owned process/reset/prewarm/replay/storage, average60.52s. **DB20 estimate1210.468s=20.17min**, five times all four final condition/policy observations; observed-min/max envelope19.66–21.05min, not a confidence interval. Initial pre-fix source block is retained separately; it is not pooled or used to choose faster cases.

Historical S3 SIM API/storage estimate1664.43s=27.74min excluded exhaustive audit and S5 overhead. Final S5 development SIM whole-operation interval from experiment/receipt UTC is7.486427s including new storage/context checks (monotonic replay timing stored separately). One-condition extrapolation360× gives**2695.114s=44.92min**. Combined S5 execution forecast~**65.09min +preparation/remaining orchestration**, with substantial scope/host uncertainty. This is an operational UTC estimate, not client latency or a pilot guarantee. Preparation cached default5.926s; clean verified-cache import/preparation6.836s; reuse6.069s. Online acquisition/network/fresh install and S6 analysis are not included. Hậu needs later designated-host pilot before S7 freeze; no runtime promise on another machine.

## 16. Storage/ZIP/GitHub implications

Actual final DB artifacts1.438–1.651MB/run;20-run forecast**30900805B stored**, logical184992570B excluding small outer-manifest overhead. Historical SIM three-policy stored forecast2465101920B; fixed S3 sample combined logical/stored extrapolation~51.530GB logical. Combined forecast**2496002725B (~2.50GB stored)** versus~**51.715GB logical**. SIM sidecar/new metadata overhead and other conditions vary, so these are estimates. Streamed creation/audit does not materialize52GB plaintext.

With the2.5GB forecast, working raw+Git pack+final ZIP including both raw and.git can approach10GB if all raw is committed; allow at least12GB disk plus existing environment/data/margin, more if unpacking all logs (over52GB). Current workspace free-space snapshot~89.3GB is sufficient for that stated forecast (capacity.json), not a guarantee for Hậu's host. Current S5 committed only compact evidence, not multi-GB temporary outputs. Final official evidence must be handed over complete under results/ per rubric; no record/repeat/condition reduction.

[GitHub regular-Git guidance](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) blocks individual files over100MiB and recommends small repositories; [release guidance](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) specifies assets under2GiB (consulted2026-11-28). A complete2.5GB archive needs agreed distribution/parts, not a single oversized Git blob/asset. Propose checksummed lossless release/shared-storage parts plus full results/ in final rubric package; agree before S7. No upload/LFS migration, data deletion or automatic scope reduction performed.

## 17. Actual verification results

Full baseline **579 passed/89.28s**. Initial driver unit **19 passed/1.90s**; initial driver+CLI **41 passed/6.11s**. Intermediate full **631 passed/348.20s** is retained. After the status-propagation regression/fix, final full **632 passed,1 warning in333.83s**, zero failures/errors/skips, exit0: all579 prior tests plus26 driver/storage,23 CLI/plan and4 full-DB integration tests. The unchanged Starlette TestClient/httpx deprecation is confined to old in-process unit transport imports; production driver uses real HTTP, and actual CLI smoke/execution emitted no such warning. No dependency update/suppression to conceal it.

Prepare/new-root/reuse15-file byte equivalence, dry-run380/no root, actual real smoke, development2-run execution, frozen raw schema, compression/ZIP and source/security review all passed. Intentional bad-checksum1 and unavailable-S6 status3 checks passed their expected negative outcomes. Pip consistency/whitespace/staged/security/publication commands are recorded in the final ledger/handoff. Existing47 dependency pins unchanged. Command argv/stdout/status under docs/s5/commands.json, cli_commands.json, text logs and final.xml; no unrun check labeled PASS.

## 18. Actual bugs and regressions

First sim-only smoke assumed three-column counterexample.csv had six phase columns and failedValueError. Added explicit fixture-only phase adapter preserving original bytes. First real smoke then exposed missing ghost_reserve_bytes in tiny scenario and failedKeyError; added exact floor(B/10), no minimum adjustment. Failed roots sim-smoke-01/http-smoke-01/http-smoke-debug and logs retained; corrected sim-smoke-02/http-smoke-02 passed all six cases. Unit smoke/tiny driver tests guard both adapters. Review added reservation recheck/cleanup and publication-failure preservation tests; no fabricated pre-fix test failure.

Final orchestration review exposed a real status-propagation gap: a delegated runner returning status=failed without raising could still complete the matrix. New isolated regression actually failed (DID NOT RAISE,1 failed/1.34s; status_before_fix.txt). Added explicit status=ok guard before receipts/completion. Regression then passed (1/1.07s; status_after_fix.txt). Earlier631-test/parity/storage/execution evidence and exact pre-fix runner bytes are retained, not treated as final-source equivalence. Full tests and four-condition parity are rerun with the guard, and a new development execution root is used. No cache algorithm/parity mismatch found or expected results adjusted to conceal one.

## 19. AI log

AI-LOG.md records actual implementation/extractions, explicit storage extension, corrected S3 size interpretation, adapter failures, full parity, warning disposition and actual CLI checks. No fictitious rejected bug, clean candidate claim, independent Hậu signoff or official findings. BENCHMARK.md is a draft technical runbook, not an assertion that fresh-clone Hậu acceptance already happened.

## 20. Commit/push status

Stage message `feat: implement benchmark orchestration and reproduction CLI`, after relevant checks. Push only origin/feat/research-core, no force/history rewrite/main merge. Final handoff verifies literal local=remote SHA, clean tracking/tree and unchanged main. Security review scans actual ignored password absence, credential/private-key patterns, environments/large/raw data and source/evidence hashes; no findings. Large data/raw outputs, database volume/.env/venv remain excluded. README updates are operational; scientific schema/config and policy behavior stay frozen.

## 21. Known limitations/blockers

No S5 blocker. Single serial local core; run one CLI instance at a time on an otherwise idle host. No automatic resume, hard-crash raw may be incomplete but cannot masquerade as completed. New roots required for source/config/machine changes. PG statement counts only completed calls; failed outcomes preserve unknown fields. Sampled RSS is not logical memory/continuous peak. Local development DB includes shared QA extras; official dedicated environment/content freeze remains S7. Runtime/storage forecasts limited conditions/one host. S6 aggregation/matched recovery/plots/final verifier explicitly pending; no official380-run execution or independent reproduction yet. No scientific configuration change, main merge or S6 implementation. After final validation owned API processes and Compose PostgreSQL are stopped, named volume/.env retained (cleanup.json); no unrelated project changed.

## 22. S5 verdict

**S5 PASS** for execution/CLI/380-run plan/five-repeat paired scheduling, complete four-condition DB parity, timing/reset/prewarm evidence, lossless feasible storage/failure protection, runtime/storage review and regression tests. Stage commit/push verified in final handoff. Acceptance12/12 after publication; developer verification only. Stop at S5.
