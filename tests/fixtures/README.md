# Fixtures — tests only
- `normalized.csv`: synthetic normalized trace for parser/workload, 10 rows; real-trace length/eligibility constraints may be overridden in unit tests only.
- `workload.csv`: 10 hand-written requests from `fixture.json`; B=2500, values 1024 B, ASCII keys, phases 2/2/2/4. Phase scan is a test boundary, not generated pollution (is_scan=0). Not an admissible real-data scenario. Core workload namespace checks relaxed only for this fixture.
- `expected.json`: exact per-phase hits/misses, total SQL counts and expected derived metrics. Timing expected from raw_example only (not from real API). Real fixture API must match hit sequence and SQL counts, not artificial timings.
- `raw_example.json`: deliberately fabricated test rows with simple durations, not full run manifest; only exercise aggregation functions. Verifier for real results must reject fixture_only, incomplete manifest or fake trace. Missing real run information must never be manufactured.
- These fixtures establish the initial G0 reference in this new repository. Công and Hậu verify them independently. Unit tests may add local test data under their own test files; shared fixture changed only with all approvals. No files here go into results/raw.

- `counterexample.csv` / `counterexample.json`: user-authorized S0 preflight aabbaabb, B=2200.
- `SHA256.json`: exact-byte inventory (excludes itself); original files retain Kit bytes except this README.
