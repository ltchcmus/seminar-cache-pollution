# Final release readiness

F2 release integration, environment checks and source identity are recorded in the [release report](F2_RELEASE_REPORT.md) and [release manifest](RELEASE_MANIFEST.json). Benchmark authorization remains `HOLD_PENDING_PUBLICATION_CONFIRMATION`.

**F2 status: RELEASE_FROZEN** at `seminar-v1.0.0` → `229d327f4a4653891805eb81c3e95fc902a2afc4`.

**Technical verdict — READY FOR F2.** The validated executable candidate is `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6`. F1.5 closure adds documentation and QA receipts. The measured source, tests, lock and frozen experiment configuration retain the candidate Git content.

**Publication verdict — PENDING_INSTRUCTOR_CONFIRMATION.** Confirm the Classroom limit and an acceptable full submission arrangement before official release approval. Preserve all request records, scientific outputs and Git history for every approved arrangement. [Publication feasibility](PUBLICATION_FEASIBILITY.md)

| Acceptance item | Result |
| --- | --- |
| 1. Fresh public clone at the candidate SHA | PASS. Full Git history and 798 tracked files. |
| 2. Fresh environment and dependencies | PASS. CPython 3.12.5, all 47 lock entries, pip check. |
| 3. Fresh inputs | PASS. Both publisher prefix SHA256, ten workloads and 26 descriptors. |
| 4. Real PostgreSQL and HTTP | PASS. New volumes, real SQL and HTTP, 6,896 verified payloads. |
| 5. Mandatory full regression | PASS. 874 tests, zero failures, errors or skips. |
| 6. Final eight-run pilot | PASS. Four SIM and four DB runs after regression and smoke. |
| 7. Independent replay | PASS. 288,000 decisions. |
| 8. DB parity | PASS. Four exact DB workloads and 48,000 matching requests. |
| 9. Claims, tables and figures | PASS. 1,024 claims, 20 mappings and 40 image files. All 20 figures visually inspected. |
| 10. Raw and completed verification | PASS. Both scopes independently exited 0. |
| 11. Official rejection of pilot | PASS. Official scope exited 1. |
| 12. Corruption and interruption | PASS. Full maintained regression and final independent missing-mapping regression. |
| 13. Findings | PASS. Current dispositions recorded for every known finding. |
| 14. Security and reproducibility | PASS within recorded source, history and clean-clone scope. |
| 15. RC1 historical files | PASS. 142 SHA256 checks against the protected tag. |
| 16. Frozen scientific design | PASS. Original configuration, inputs, algorithms and scientific contract. |
| 17. Core dry-run | PASS. 380 unique runs, 21,840,000 requests, five repeats, deterministic order. |
| 18. Official runbook | PASS. F2 release plus execution, verification, evidence retention and failure handling. |
| 19. Permanent quality constraint | PASS. Full raw evidence and complete scientific scope retained. |
| 20. Candidate branch publication | F1.5 closure is the documentation and evidence commit on `fix/rc1-qa-findings`. The final Git handoff records the remote SHA and protected ref checks. |

H43/T35 are conditional NOT_RUN. H44/T36 are optional NOT_COMPARABLE. All 80 applicable groups remain supported by passed tests or their recorded scoped evidence. The next authorized step follows [the F2 release plan](F2_RELEASE_PLAN.md). [Final validation report](F1_5_FINAL_VALIDATION_REPORT.md)
