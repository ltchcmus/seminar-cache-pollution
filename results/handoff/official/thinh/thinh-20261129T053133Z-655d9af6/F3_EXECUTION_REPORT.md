# F3 execution report

The frozen `measure reproduce` command exited successfully and produced one terminal execution receipt, one evaluation receipt and 380 successful run receipts. The CLI scheduled and completed the entire frozen plan on the designated Windows host.

| Item | Observed value |
|---|---|
| Attempt | `thinh-20261129T053133Z-655d9af6` |
| Frozen tag and commit | `seminar-v1.0.0` / `229d327f4a4653891805eb81c3e95fc902a2afc4` |
| Plan SHA256 | `3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94` |
| Experiment session | `6e8a3dbaa7038a838c5d67cf08328565` |
| UTC start and finish | 2026-11-29T06:59:15.935869+00:00 to 2026-11-29T09:44:12.443625+00:00 |
| CLI wall time, including evaluation | 9,896.5 seconds |
| SIM | 360 runs and 21,600,000 request decisions |
| PostgreSQL | 20 runs and 240,000 request decisions |
| Versions | CPython 3.12.5 and PostgreSQL 160015 server version number |
| Power at launch | Windows Balanced, AC connected false, battery 85% |
| Battery after execution | 42% |
| Competing Docker workloads at launch | 0 |
| Exit codes | Replay 0, owned PostgreSQL shutdown 0 |

Run command

```text
python -m measure reproduce --profile core --purpose official --offline --data-dir data/s7-development/thinh-workspaces/thinh-20261129T053133Z-655d9af6/inputs --output data/s7-development/official-staging/thinh-20261129T053133Z-655d9af6
```

The prepared-input audit and console transcript are `measurement-input-audit.json` and `execution.txt` beside this report. The original attempt is `data/s7-development/official-staging/thinh-20261129T053133Z-655d9af6`. Its `manifests/experiment.json`, `manifests/execution.json`, `manifests/evaluation.json` and `manifests/run_*.json` record identity, completion and per-run evidence. Task 3 records the standalone verification and independent all-run scientific audit.
