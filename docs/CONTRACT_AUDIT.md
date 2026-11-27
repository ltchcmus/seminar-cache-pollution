# Contract audit — S0.1 resolved, G0 version 2

Baseline: `f78506f10e9b90dc57f0d8fcddbb04e7902cf878`. The original S0 audit/NO-GO remains in Git history and docs/S0_REPORT.md. Explicit user decisions in S0.1 resolve the findings below; approved implementation details and evidence are in CONTRACT_DECISIONS.md and SCHEMA.md. No prior repository precedence, multi-owner core implementation, independent QA acceptance or benchmark result is assumed.

| ID / original severity | Original finding / location | Current resolution | Status |
|---|---|---|---|
| A01 / administrative | Kit old repository/G0/branch instructions conflict with fresh initialization. | Retain S0 resolution: user instruction governs, sole core owner Công, existing local main. | resolved |
| A02 / High | Protocol §2 window 1000 versus DB config 200. | SIM 1000/post 30000, DB 200/post 6000; 3 windows/0.95, end-of-third count, null+censor limit and trivial thresholds consistent across docs/config/schema. | resolved |
| A03 / Medium | Policy duplicate/admission/rejection counters incomplete. | New resident insertions only; duplicate recency only with no LFU frequency increase; classified rejects, separate ghost/resident eviction and logical bytes, caller exactly-once. | resolved |
| A04 / Medium | Minimum budget and exact seeded RNG recipe unspecified. | Smallest B leaving 16*Cmax after floor ghost reserve, equal effective B; CPython 3.12.5 local seeded shuffle, identity seed and nested prefixes invariant across capacities/policies/repeats. | resolved |
| A05 / Medium | Snapshot key contract absent; global peak cannot yield phase peaks. | Detached pure JSON with sorted key lists, explicit hot-set ties; phase maximum includes opening state/mutations, scalar accounting, key lists at boundaries. | resolved |
| A06 / Medium | Client duration mislabeled service time; wall boundaries/percentiles ambiguous. | Serial end-start HTTP latency, separately measured service/PG only, phase boundaries/measured-wall sum, nearest rank successes, unavailable reasons and all-issued SELECT denominator. | resolved |
| A07 / scope | Generic fallback versus pinned traces. | cluster052 SIM/DB and cluster017 SIM pinned, no automatic substitution; S2 acquisition pending, copied source hashes not claimed locally verified. | resolved |
| A08 / informational | Normalized fixture prefixed keys versus one-byte workload keys. | Explicit intentional mapping; all original fixture bytes and hit/miss expectations unchanged. | resolved |
| A09 / informational | Policy/phase counter aliases and peak semantics. | admission_rejects→rejects, evictions→resident_evictions, ghost separate; deltas only for cumulative event counters, not phase peaks. | resolved |

Critical findings: none recorded in S0. High A02: resolved. Unresolved findings: none. Developer checks verify contract/config/schema, finite arithmetic and independent fixtures, not behavior of a production policy that does not yet exist. Actual evidence: docs/s01/verification.json and commands.json.

Research question, primary medium-budget/25%-scan serial PostgreSQL comparison, baseline/proposed policies, LFU, traces, phases and >=5 repeats are unchanged. Frozen definitions use contract/schema v2; historical S0 provenance and v1 synthetic fixtures remain immutable. S7 execution/data/machine freeze and independent acceptance remain required before official measurement. Stop after S0.1, no S1 work.
