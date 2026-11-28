# Workload and fairness validation

Independent CSV parsing reads both exact 8-MiB publisher prefixes, counts operations and eligible reads in source order, verifies singletons and timestamp inversions, and reserializes the three normalized slices. The oracle matches all ten workload byte streams with independent local seeded permutation and exact scan replacements. Non-scan keys and source indices are preserved. All 26 descriptor hashes, controls, five repeats and B calculations pass.

The independent budget uses 1088 plus UTF-8 key bytes, distinct original working-set keys, rational capacity fractions and the minimum supporting sixteen maximum-cost resident objects after ghost reserve. All compared policies have identical total logical B. Two-hit spends floor(B/10) on marker metadata. Its resident capacity consequently differs and that is a scientific trade-off.

F1.3's complete pilot was independently replayed using a separate OrderedDict oracle over all 288,000 requests. DB audit checks all SQL flags and actual pg_stat_statements phase deltas; SIM SQL/HTTP fields remain unavailable/null. Each replay reconstructs closing resident/ghost sets, phase peaks including opening state, hot keys from pre-phase frequency with lexical ties, and retention denominator. All DB cells have the same 6896-row prewarm digest and identical serial no-retry configuration.

Independent run enumeration builds the product of traces, capacities, scan fractions, policies and repeats and matches the 380-run plan. LFU is SIM-only supplementary. Measurements remain from F1.3 source with its original session/source fingerprints. F1.4 changes only tests and documentation and therefore reuses that raw bundle without relabeling measurements.
