# Thịnh's RC1 scientific review

Read [the review summary](Thinh_RC1_Review_Result/00_REVIEW_SUMMARY.md), [the test ledger](Thinh_RC1_Review_Result/03_TEST_LEDGER.csv) and [the findings](Thinh_RC1_Review_Result/04_FINDINGS.md). The source, independent tests, minimal failing regressions, unapplied patch proposals and compact evidence are in the review folder.

| Edition | Files in ZIP | Bytes | ZIP SHA256 |
|---|---:|---:|---|
| [Compact PR archive](Thinh_RC1_Review_Compact.zip) | 81 | 123017 | `8ec688d9fcd8377656e7fa4b17a819dd6b3cf0dc89e9d9e86b3f9e22cf882024` |
| Full external `Thinh_RC1_Review_Result.zip` | 223 | 31196848 | `781a21df6236bda6e0bf2fa90477660e04c16900f39c27318388d3626c239401` |

The full external edition also contains the original fresh pilot under `evidence/pilot/`. The compact edition retains the per-file inventory and hashes, reproduction commands, logs and derived checks. Each edition has its own `SHA256SUMS.txt`. From an extracted copy, run `python tests/verify_delivery.py` with Python 3.12.
