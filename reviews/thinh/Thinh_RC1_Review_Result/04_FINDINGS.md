# Confirmed findings

Both findings were observed against detached RC1 `132ccb00fdb5b8e23de74c6311f6d23aada715b0` on Windows, CPython 3.12.5 with the release lock. They affect the delivery of evidence after replay. The reproductions read the immutable tagged pilot and use an isolated scratch copy for the missing-file check. Owner decisions are pending.

## T-001 — Recovery claims omit the matched control from their source lists

**Medium · confirmed.** `measure/aggregate.py:112` builds the source list for the recovered-only median and other recovery-summary claims using the treated paths. The control lookup has already been computed in `recovery.csv`. A consumer following only a claim's source artifacts and run IDs cannot recompute its claimed threshold crossings. See `docs/HANDOFF_CONTRACT.md` and `docs/EVALUATION.md` on claim-to-raw lineage.

Run `python -m pytest -q <review>/reproducers/test_publication.py -k T001` from RC1. For DB c05/s25 LRU, OBS00999 lists the scan run, but its calculation also needs `raw/db/cluster052-db-c05-s00/lru_all/run_1.json`. The same check fails for all four nonzero-scan policy/layer conditional medians. Expected both run identities in the direct source list. See the recorded assertion and command exit in `evidence/regressions.log`. The control remains recoverable indirectly through the per-run recovery table, and the independent raw replay reproduces the values.

## T-002 — Completed-evaluation verification accepts a missing figure mapping

**Medium · confirmed.** `measure/verify.py`, function `run`, verifies raw evidence and exported CSVs, then writes the verification receipt. It does not check that a completed evaluation still has its figure mapping. `measure/runner.py:103` records evaluation completion and figure count. The claims file names `figures/plot_data.json` as its figure reference. This leaves a published bundle able to pass the documented re-audit with a broken claim-to-figure reference.

Run `python -m pytest -q -s <review>/reproducers/test_publication.py -k T002`. The test confirms the original receipt and mapping exist, then removes the mapping only from a scratch copy. Expected nonzero verification for that incomplete evaluated bundle. Actual production CLI exit was 0, reporting eight verified development runs; the independent regression therefore failed. See `evidence/regressions.log`. Raw numbers are still available. This finding concerns completed delivery and the meaning a recipient can assign to a successful re-audit.

## Reproduction and severity

`05_FINDINGS.csv` is the owner ledger. `07_FIX_PROPOSALS.md` explains each standalone patch and retest scope. Evidence paths and the two failed assertions are included in the checksum manifest. Neither finding establishes a wrong policy outcome, a wrong pilot headline value, or a need to rerun identical raw measurements for a documentation-only correction.
