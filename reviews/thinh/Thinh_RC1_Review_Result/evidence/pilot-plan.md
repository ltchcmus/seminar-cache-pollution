# Predeclared QA pilot

Use the tagged pilot-paired profile once on a fresh, separately named PostgreSQL instance after the baseline suite. The eight executions cover cluster052, 5% capacity, zero and 25% scan replacement, LRU and bounded two-hit, repeat one, on both layers. Keep all four 12,000-request DB runs and four 60,000-request simulation runs. No selection by outcome. Reconstruct hits, SQL counts, latency and recovery independently. The full registered run plan is inspected in dry-run mode only.

Differential stress uses seed 20261127 at budgets 100, 330, 800 and 2400 bytes, 500 requests per policy/budget. Include hand-specified shared fixture and the small counterexample at budget 2200. These are functional QA, outside the measurements.
