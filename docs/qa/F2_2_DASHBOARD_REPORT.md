# F2.2 dashboard delivery

Cache Pollution Lab is an optional local system under [dashboard/](../../dashboard/README.md). It adds 11 views from research overview and replay through evidence verification and the seminar guide. The standard library server and static frontend use the existing research runtime without adding to `requirements.lock`. The [feature matrix](../../dashboard/FEATURE_COVERAGE.md) maps controls to the actual source, results and tests.

The dashboard branch starts at main `e875d32898f646b6a5389a9e138b11cd922b04fc`. Frozen tag `seminar-v1.0.0` identifies `229d327f4a4653891805eb81c3e95fc902a2afc4`. The production fingerprint remains `9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483`. The CLI, scientific configuration, lock, tests, and tracked measurements match the frozen source. The dashboard launches only development work from an independently checked worktree, with separate inputs, PostgreSQL projects and evidence roots. The official matrix is inspectable through dry-run and official evidence through the verifier.

In the actual live walkthrough, three repeated requests under LRU corresponded to one real SELECT. The same sequence under Two-hit corresponded to two real SELECTs. The original fixture and counterexample preserve `6/6/5` and `2/8/2` modeled misses for LRU, Two-hit and LFU. The eight-run pilot remains development evidence. The dashboard and PostgreSQL processes must be stopped before any official measurement.

**Dashboard readiness is DASHBOARD_READY.** The final Chrome walkthrough, capture checks and 14 dedicated tests passed. The retained pilot and interruption output paths are recorded in the [API audit](../../dashboard/evidence/api-audit.json). The screenshots come from actual browser runs. The source comparison and 874-test collection preserve the applicability of the prior F1.5 regression result. F2.2 did not execute the official benchmark.

[Test report](../../dashboard/TEST_REPORT.md) · [Demo guide](../../dashboard/DEMO_GUIDE_VI.md) · [Known limitations](../../dashboard/KNOWN_LIMITATIONS.md)
