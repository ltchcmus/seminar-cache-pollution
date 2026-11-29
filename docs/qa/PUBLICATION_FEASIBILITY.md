# Publication and storage feasibility

## F2 submission decision

The designated disk exposed about 76.7 GB free during F2. Use the F1.5 projections below for planning. F2 ran a dry-run and database readiness checks, so there is no new measured core runtime or storage total. Budget staging, a temporary verification copy, derived outputs, native Git blobs, an independent ZIP64 copy and existing QA. Retain at least 20 GB free and prefer 30 GB. Keep every compressed request file with its stored and logical digests and per-run receipts.

The standard plan is to copy the verified official bundle into its publication root, verify checksums and schema/record counts, then push complete run bundles in fast-forward batches. Verify an anonymous clone and package the full working evidence and Git history in a ZIP64 archive. Check each blob and push pack against GitHub's current limits. [GitHub file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) · [GitHub push limit](https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit)

The Classroom size limit and permitted alternatives are unknown. Ask the instructor for the maximum per-file and total size, whether a full ZIP64 is accepted, and whether lossless archive parts or a full archive via approved storage are allowed. Confirm access requirements and retention. For an approved alternative, verify extraction, all checksums, schema and counts, numerical equivalence, and reproducibility against the full source bundle. Temporary ignored staging is a working location. Final delivery requires the full verified evidence.

## F1.5 publication disposition

**PENDING_INSTRUCTOR_CONFIRMATION.** The course-specific Classroom upload limit and permitted submission format remain **UNKNOWN**. Confirm whether the instructor accepts one full ZIP64 including Git history, a set of verified lossless archive parts, or a complete ZIP64 hosted in a specifically approved location with an accessible manifest. Each option retains every raw decision, full scientific outputs and Git history. Verify access from an unauthenticated session as applicable and record the approved arrangement before official measurement.

GitHub currently warns at files above 50 MiB and blocks files above 100 MiB. Its documentation also describes a 2 GiB single push limit. Keep native Git publication batches below 512 MiB as a practical target and check actual file size and prospective pack size before each push. Use only ordinary fast-forwards. [GitHub large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) · [GitHub push limit](https://docs.github.com/en/get-started/using-git/troubleshooting-the-2-gb-push-limit)

The final pilot used 34,285,653 bytes of stored raw, including 31,461,200 gzip bytes, and 567,415,194 logical raw bytes. The bundle occupied 39,632,248 bytes with 5,346,595 bytes of derivatives and receipts. The largest raw file was 5,394,522 bytes. The regeneration scratch tree used 39,632,248 bytes. The main repository had about 35.8 MB of Git storage, 59.4 MB of tracked working files and 76.7 GB of free disk. The ZIP64 pilot test checked SHA256 and CRC for all 142 members. The embedded storage receipts and independent verification established logical sizes, record counts and content equivalence before packaging.

Scaling the four runs per layer to 360 SIM and 20 DB yields **2.56 GB stored raw**. Budget **0.254 GB for derivatives** using 380/8 scaling and **5.72 GB for the final ZIP** when reserving space for publication evidence in the working tree and Git. The measured pilot runtime and raw verification inform a projection of **70 minutes for raw execution and 25 minutes for one raw verification pass**. Allow more time for complete evaluation, separate verifier passes, source and host variation, retries of a whole failed attempt and packaging. Keep 20 GB free at minimum, preferably 30 GB for staging copies, Git, archive creation and prior attempts. Keep request logs compressed and stream their verification. [Measured storage and projection inputs](evidence/f1_5/storage.json)

## Historical F1.3 estimates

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
