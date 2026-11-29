# Known limitations

- The dashboard is a local single-user tool and has no remote service mode. Closing Chrome cancels neither a running dashboard job nor an owned DB service. Use the runner or lab controls and then Ctrl+C in the dashboard server terminal.
- Use whole bundles copied into the documented import roots. Arbitrary folder browsing, browser upload, and cross-result aggregation are intentionally unavailable. Evidence previews are bounded. From recovery and results pages, use the full-file export for large tables.
- Backward playground steps are recorded snapshots of an actual fresh replay. The frozen policy exposes key sets publicly. The dashboard uses a read-only adapter for resident ordering and LFU buckets.
- The live lab uses the deterministic 1,024-byte value generator and four demo keys. Arbitrary key creation and custom database contents are out of scope for the lab. The playground supports exploratory payload sizing.
- Dashboard job history begins with dashboard-operated jobs. External results are available through bundle discovery. F3 is authorized and run separately. The current release has no official results.
- Prepared data, worktrees, attempt artifacts, logs, and owned volumes persist for troubleshooting and scientific traceability. The dashboard does not delete these.
