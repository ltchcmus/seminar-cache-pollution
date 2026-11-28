# S7 pilot — not official research results

Eight actual clean-candidate pilot runs (four SIM/four DB), primary cluster052,c05,s00/s25,LRU/Two-hit,repeat1. Full60000/12000 requests are retained under s7-rc1. The experiment manifest names the actual measured source commit and environment. Copying this root for public audit does not create new executions or repeats. No official380-run benchmark or independent teammate QA is claimed.

Verify from repository root after pinned setup: `python -m measure verify --results results/pilot/s7-rc1 --profile development`. Default core verification must reject it. See docs/S7_REPORT.md, docs/s7/pilot-parity.json and docs/s7/fairness.json. Pinned Twitter source attribution/transforms: docs/DATASET.md and docs/WORKLOAD.md.
