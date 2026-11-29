# F3 official verification report

**PASS** for the canonical attempt thinh-20261129T053133Z-655d9af6. The frozen CLI completed on 29 November 2026. Standalone verification returned exit 0 at raw, completed and official scopes. The full independent policy and statistical audit and the independent regeneration also returned exit 0.

| Evidence | Verified result |
|---|---|
| Source | 229d327f4a4653891805eb81c3e95fc902a2afc4 at seminar-v1.0.0 |
| Expected plan | 3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94 |
| Measurement session | 6e8a3dbaa7038a838c5d67cf08328565 |
| Evaluator raw receipt hash | ea944a78c4a3c0afbcd5d7a7bc3f40447b7311e99e37abc3f561b53aa9b400a8 |
| Independently counted decisions | 21,840,000 across 380 runs |
| Frozen inputs | 26 workload descriptors. Source, slice, workload and budget checks in measurement-input-audit.json. |
| Policy replay | 76 deterministic policy/workload/budget combinations. The oracle's decision sequence was checked against every record in all five repeats. |
| Run and phase exports | 15,580 per-run metrics and 44,080 phase rows |
| Paired comparisons | 10,250 repeat-level deltas and 8,200 across-repeat rows |
| Distributions | 3,116 Type 7 summary rows |
| Recovery | 11,400 post windows, 380 per-run records and 76 recovery summaries |
| Published lineage | 11,696 claim rows, 20 figure mappings and 12,590 figure inputs |
| Derived regeneration | 3,100 copied raw files matched stored bytes and SHA256. 10 regenerated evaluation files matched byte-for-byte. |

## Methods and provenance

The independent replay compared each request against the pinned workload row, then checked the policy decision with the frozen independent reference. It checked phase sizes, resident and ghost state, evictions, modeled backend reads, PostgreSQL statement deltas, client-timestamp latency, timing boundaries, throughput, retained hot keys, paired effects and exact integer recovery thresholds. CPU and RSS entries are producer observations. They were checked for consistent reporting rather than independently measured.

The regeneration copied raw evidence and execution manifests into a separate ignored root and verified the copy by inventory and SHA256. The tagged evaluator regenerated the outputs and passed official verification again. Root claims, summary, phase-window CSV, and plot mappings matched exactly. All 20 PNG pixel comparisons matched. The completed verifier validated the 20 regenerated SVGs. SVG renderer metadata is outside the pixel comparison.

The CLI results are in verification/raw.json, verification/completed.json and verification/official.json. The independent and regeneration receipts are verification/independent.json and verification/regenerated.json. The distinct canonical F3 process and its runtime environment are documented in F3_EXECUTION_REPORT.md. The publication inventory links the raw, evaluator and analysis artifacts.
