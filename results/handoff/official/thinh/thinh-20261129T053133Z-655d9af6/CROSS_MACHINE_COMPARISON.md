# Cross-machine comparison

**Awaiting Hậu's independently verified official bundle.** Thịnh's canonical run passed all official checks. At the latest check there was no Hậu official-results branch, pull request or local bundle to compare.

The canonical attempt is thinh-20261129T053133Z-655d9af6 on seminar-v1.0.0 at 229d327f4a4653891805eb81c3e95fc902a2afc4. Its machine session is 6e8a3dbaa7038a838c5d67cf08328565. F3_OFFICIAL_VERIFICATION_REPORT.md records the 380 verified runs and 21,840,000 independently replayed request decisions.

After receiving Hậu's recorded input provenance, environment and archive, verify the official scope on the frozen checkout. Run compare_machines.py with the two verified evidence roots and an output Markdown path. It checks exact decisions, matching logical metrics, PostgreSQL counts, per-window recovery, positions and independent timing summaries. No cross-host difference is reported until that evidence is available.
