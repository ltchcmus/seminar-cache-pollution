# F1.3 publication and storage feasibility

Measured from the isolated eight-run QA pilot. Values in GB use base 10. Projections describe capacity planning only.

| Item | SIM | DB |
| --- | ---: | ---: |
| Pilot logical raw bytes | 530,362,152 | 37,062,223 |
| Pilot stored raw bytes | 28,103,405 | 6,233,794 |
| Pilot gzip bytes | 26,434,331 | 5,078,391 |
| Projected official logical bytes | 47.733 GB | 0.185 GB |
| Projected official stored bytes | 2.529 GB | 0.031 GB |
| Projected official gzip bytes | 2.379 GB | 0.025 GB |

Four runs per layer are scaled to 360 SIM and 20 DB, multipliers 90 and 5. This yields 2.560 GB of stored raw evidence. Other traces, fractions, budgets, LFU and environment may change sizes. The pilot derived outputs are 5,322,156 bytes including 3,021,958 bytes in the figures directory. Budget 0.253 GB for derived output using a conservative 380/8 scale, including mapping/facet differences. The largest measured raw file is 5,394,522 bytes. Core artifact sizes have not been measured.

The repeated evaluation retained 34,337,199 duplicate raw bytes in scratch and 39,679,974 total bytes. Peak observed disk allocation change during the pilot was 449,945,600 bytes from 949 half-second samples. Host allocation includes Docker and OS effects. The current .git directory was 35,530,852 bytes at audit. Native Git may share objects, but allowing one extra copy of stored outputs gives a conservative 2.849 GB object budget. The ZIP64 prototype measured 134,004,772 bytes, 1785 members, and passed per-member SHA-256 and ZIP CRC checks including .git. A submission ZIP including .git and a full working tree is budgeted at 5.761 GB. Reserve at least 20 GB free, preferably 30 GB for retained attempts and a second independent reproduction. The observed free space at the audit was 78.265 GB. Keep gzip in place and stream validation.

Pilot wall time was 481.28 seconds. Weighting actual per-run receipt intervals gives a raw core scenario projection of 92.8 minutes. Scaling the measured raw verifier wall time by projected-to-pilot logical bytes gives 35.5 additional minutes for one reader pass. Their illustrative sum is 128.2 minutes before additional setup/plot/finalization margin. Standalone completed verification or repeated aggregation costs separate passes. This estimate assumes an otherwise idle comparable host and narrow pilot representative input. Treat 3–4 hours as an initial window and reserve extra time where host or evidence differs.

GitHub's documented ordinary Git file warning is above 50 MiB, with files larger than 100 MiB blocked. It recommends small repositories, ideally less than 1 GB with less than 5 GB strongly recommended. The documented maximum single push is 2 GiB. Checked official documentation on 2026-11-28 (Asia/Saigon). [File and repository guidance](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) · [Push limit](https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit)

Keep every immutable run and receipt under its original artifact path. Store per-run lossless gzip plus logical/stored SHA-256, retain all request-level records and publish checkable inventories. Check every file and prospective pack, then push ordinary fast-forward evidence batches below 512 MiB. Verify an anonymous public clone and complete ZIP with .git and member digests before submission. Never expand or duplicate the full logical dataset in Git. Classroom limit is **UNKNOWN** pending an authoritative course announcement or instructor confirmation. Resolve that external submission constraint before F2. Retain the complete validated dataset if a separate approved publication format becomes necessary.

[Measured storage](evidence/f1_3/storage.json) · [Projection inputs and totals](evidence/f1_3/projection.json)

## Permanent research-quality gate

From F1.4 through final submission, scientific correctness, reproducibility, complete evidence and submission requirements take precedence over storage size, execution time and publication convenience. Preserve all 380 runs, five repeats, request counts, datasets, policies, conditions, metrics, precision, analyses, recovery observations, claims, required figures, meaningful tests and neutral or unfavorable results. Preserve Git history.

Any storage transformation requires lossless round-trip verification with stored and logical checksums, record counts, schema checks, numerical equivalence and reproducibility. Verified redundant copies and reproducible environment/build caches may be removed only after complete authoritative evidence is retained. ZIP64 and lossless compression are permitted. A hosting or Classroom limit is a publication blocker requiring an instructor-approved compliant alternative. Scope reduction cannot resolve that blocker. The same conditions are mandatory at final release acceptance.
