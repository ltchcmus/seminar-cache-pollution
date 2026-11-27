# 06 — V4 Collaboration & Evidence Contract (Công → Hậu → Thịnh)
**Scope:** operational ownership, QA, research evidence, report/video. The initial docs/CONTRACT.md established in this new repository controls API, raw schema, algorithm and experiment semantics; this document does not override it. All three confirm actual SHA at each handoff; no auto-approval.

## H0 — Preparation (now, parallel)
- Công: run S0 or return existing S0 report; follow one-stage prompt loop. Sole source owner, no code waiting on teammates.
- Thịnh: give P0.2 dataset files/checksums to Công; build report skeleton, literature, storyboard, 60–90s AI intro with illustrations only. May use verified P0.2 descriptive statistics labeled as such, not performance results.
- Hậu: prepare test machine/checklist if available. No obligation to write source or run official before candidate.

## H1 — Công hands off runnable candidate at S7
Required record in `handoff/CORE_HANDOFF.md` (or equivalent documented repo path):
- Repo URL, exact candidate commit SHA, tag if actually created, branch, code/config hashes, clean worktree status, prerequisite versions and lock.
- Exact fresh-clone install, test, prepare, smoke, real pilot, full reproduce, aggregate, verify commands **verified against actual CLI**; path to workload manifest and expected scenario index; offline acquisition procedure and hashes.
- Actual unit/integration/smoke logs, real pilot results (separate from official), simulator/DB serial parity, DB query evidence, payload integrity, known limitations.
- Run directory layout, runtime/disk estimate based on pilot, DB startup/cleanup instructions that do not destroy unrelated data, designated benchmark host. Freeze scientific config before official; record group signoff.
- Technical media pack for Thịnh: architecture diagram/spec, policy semantics, explanation of logical budget vs RSS, actual code/CLI screenshots or demo pointers; no fabricated screens. Redact secrets.
Acceptance: Hậu can clone the exact SHA and use runbook without local hardcoded paths. If failed, report blocker and Công repairs. No independent PASS merely from developer logs.

## H2 — Hậu hands off QA & official measurements (S8)
Hậu owns real execution, independent evaluation/bug finding. Start from clean clone; no source edits. QA then measurement; only run on own local systems. Official full SIM + DB on one designated host sequentially. Five actual runs per condition (or explicit reason and count). Separate pilot, failed attempts, independent reproduction and official results roots; keep raw immutable. If scope needs trim choose with group before freeze. Do not combine machines' latencies.
Required artifacts (suggested `handoff/`, raw paths according to actual repo):
- `QA_REPORT.md` with tests PASS/FAIL/SKIP/BLOCKED, command/exit code, environment, commit, log paths, actual endpoint/DB checks, counter/invariant evidence, failures.
- `FINDINGS.md` or issues with severity, SHA, exact command, expected vs actual, minimal reproducer, log/file+line, impact, fix/retest state. No editing source to hide problems.
- `MEASUREMENT_HANDOFF.md`: candidate and config SHA; dataset/workload hashes; machine/version; official root path; run IDs/attempts; planned/completed/failed counts; exact commands; `verify` output; summaries/plots/claims index; limitations, exclusion justifications, independent reproduction path. Actual media clips/screenshots of benchmark and logs (not generated). Do not invent results when absent.
- Raw official artifacts and derived summaries/plots; SHA256 manifest for transfers; use accessible shared path or git commit, not private local path alone. Send report and actual logs, not screenshots only. No secret material.
Acceptance: Thịnh can locate every claim in raw, independently recalculate sample counters/percentiles, and distinguish simulator modeled reads from actual PG SELECTs. If verifier fails, no headline until repaired or explicitly narrowed. Hậu marks unresolved errors.

## H3 — Thịnh hands off publication pack (S9)
- REPORT.md <=3 pages, first line public repo link; abstract, question, related work, method, findings, recommendation, limits, sources with access dates.
- Claim ledger (claim ID, statement, layer, scenario/policy, unit, median/spread, raw paths/repeat IDs, summary location, reviewer). Link every numeric performance statement in report/slides/video/FB. No fabricated claim, no selective reporting. Distinguish logical budget from RSS; recovery requests from DB failover.
- slides.pdf, TALK.md with actual video <=8 min, accessible link; all three members speak. AI intro labeled “Minh họa cơ chế / illustrative, not measured”; real command/log inserted from Hậu. Thịnh coordinates recording Công/Hậu, not synthetic voice cloning as substitute. VIDEO_SCRIPT is draft: resolve placeholders only using H2 evidence.
- FB post starts #AWADSeminar23_3, one headline measured result + spread, question/title/video/repo. AI-LOG actual entries, self-assessment from all three, ZIP incl .git, sorted actual IDs and score, check Classroom latest rubric. Hậu tests package/links, Công reviews technical claims. Human submits; do not claim success without confirmation.

## Fix loop / change control
Hậu reports → Công makes minimal fix commit → Hậu retests affected path and paired blocks, preserves old attempts → Thịnh refreshes all affected plots/claims/video. Re-freeze with new SHA/config if needed. Never silently change algorithm, workload or denominator after seeing outcomes. Severe correctness/evidence flaws block publication of affected results; if deadline forces partial scope, state what failed and what cannot be concluded. Technical tests by Công and independent verification by Hậu are separate.

## Quick status template
`stage | owner | SHA | config hash | status PASS/FAIL/PARTIAL/BLOCKED | commands+exit | artifact paths | findings | next action | actual reviewer`
