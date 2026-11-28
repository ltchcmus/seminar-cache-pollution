# F1.3 technical QA plan

The owner will run the remaining QA on a clean F1.2 candidate using CPython 3.12.5, the lock, Docker Engine and isolated PostgreSQL. Keep separate project names and ports. Preserve the final tested source SHA, OS and dependency versions, exact commands, exit codes, JUnit and raw evidence digests. The updated [technical ledger](TECHNICAL_QA_LEDGER.csv) preserves Hậu's recorded results and identifies the 29 unavailable original H group definitions. The additional R groups below reconstruct actionable requirements from the project contracts and Kit QA01–QA16. They do not represent Hậu's original identifiers.

| ID | Priority | Coverage and pass condition |
| --- | --- | --- |
| R01 | P0 | Exact fresh install, pinned acquisition/import, offline regen and mismatched prefix rejection. H01–H04 supply known prior evidence. Compare 26 descriptors and 10 workload hashes and keep acquisition receipts. |
| R02 | P0 | Recheck serialized fixture/counterexample and all four 12k actual HTTP/SQL parity cells through both policies. Record modeled outcomes separately and derive SQL counts from pg_stat_statements. Execute H16/H18/H21/H30 in an independent owned project. |
| R03 | P0 | Run H39 eight-run QA pilot in another empty project, with prewarm digest, warmup cutoff, reset and no-retry assertions. Keep this development evidence separate from the official dataset. |
| R04 | P0 | Real connection lifecycle under startup, normal shutdown, pool exhaustion and restart. Verify explicit timeout/503, no fictitious admission or successful counters on failures, readiness recovery and owned resources cleanup. |
| R05 | P0 | Controlled client disconnect, cancellation, same-key overlap and reset contention across all policies. Verify gateway/HTTP/SQL completion semantics, generation/reset counters, and guard against stale ghost/resident state. Repeat across phases and failure orderings. |
| R06 | P0 | Interrupt CLI during raw execution and each evaluation transition. Preserve partial attempt and any receipt. Verify explicit raw versus completed scope, no in-place resume or overwrite, and new-root restart. Inspect on-disk state after external interruption. |
| R07 | P1 | Resource stability over repeated smoke/live runs. Monitor pool ownership, orphan processes/ports, CPU and RSS observations, peak disk and complete publication sizing. Verify the final QA package and public raw checksums (H45). |
| R08 | P0 | Run F1.2 regressions, all configured real tests and raw/derived corruption negatives on candidate. Re-evaluate legacy raw into a clean output, check source/receipt identity and reject pilot as official. |
| R09 | P0 | Inspect safe output paths, loopback binding, env separation, data/credential exposure, errors and process lifetime. Retain Git review ancestry and audit before release. |
| R10 | P0 | Check 380-run dry-run and five-repeat balanced plan. Defer the full official benchmark to the designated validated measurement stage. |

F1.2 already performed the Docker/PostgreSQL/HTTP gate, deterministic seed, fixture smoke, blocked-SELECT reset controls, evaluation integrity probes and full-suite execution. F1.3 expands the exact-host, fault, repeated-live, resource and packaging coverage above. F1.4 still owns broader independent algorithm, dataset and statistics integration. Alternate-platform application testing and optional external implementation equivalence remain distinct from Thịnh's prior Linux input regeneration.
