# RC1 scientific QA — CONDITIONAL

Tested `seminar-rc1` at `132ccb00fdb5b8e23de74c6311f6d23aada715b0`. The review branch starts at `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d`. Tracked executable source and scientific configuration match the branch base and the reported full-test source. Both pre- and post-review checks found a clean detached release tree.

| Evidence | Result |
|---|---|
| Existing Windows suite, actual PostgreSQL | 692 passed, 159 warnings in 1488.23s (0:24:48) |
| Distinct independent pytest cases | 86 total, 84 passed, 2 failed with confirmed evidence findings |
| Seeded differential checks | 6,000 operations across 12 of those cases |
| Paired QA pilot | 8/8 runs, 240,000 SIM and 48,000 real HTTP requests. One repeat per cell. |
| Independent raw replay | All 288,000 pilot decisions checked. Four DB-length matched simulator replays also agreed on all 48,000 requests. |
| Claims and figures | 1,024 claim rows, 20 figure mappings and 60 stored/logical sidecar pairs checked |
| Findings | Critical 0 · High 0 · Medium 2 · Low 0 · Suspected 0 |
| Matrix | 36 PASS, 2 FAIL, 1 optional NOT_RUN across 39 groups |
| Original fresh pilot storage | 142 files, 39,649,002 bytes |

**T-001.** Nonzero-scan recovery claims omit their matched control from direct source-artifact and run-ID lists. **T-002.** A completed evidence bundle can lose its figure mapping while the verifier still reports success. Both issues reproduced on the tagged pilot and this review's independently generated pilot. The reference policy, budget and matched-window checks agreed with raw pilot results.

The owner can review the two derived-evidence corrections and targeted retests before relying on the claims/figure handoff. See `04_FINDINGS.md`, `07_FIX_PROPOSALS.md` and `08_COVERAGE_GAPS.md`. This is a review recommendation. The official measurement gate remains with the integration owner.
