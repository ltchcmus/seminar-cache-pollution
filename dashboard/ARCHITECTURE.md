# Architecture

The dashboard uses Python's standard HTTP server and static JavaScript, CSS and HTML. Runtime libraries already used by the research project supply actual policy execution and process detection. No new application dependency, framework, database or CDN is needed. The editable measurement lock is unchanged.

The local server listens only on loopback. The adapter reads genuine policy snapshots and, for the frozen policy implementation, observes internal resident order and frequency buckets without modifying them. The live lab calls the existing service over HTTP and uses a fresh Compose project, independent credentials and loopback ports. Service start, stop, seeding and workloads stay inside the dashboard session's environment.

The job adapter dispatches an explicit argument allowlist to the original CLI with shell disabled, a detached verified worktree, and its own inputs and output paths. It verifies the locked source before jobs. Each DB experiment uses a fresh Compose project and port, so smoke fixture keys never flow into a pilot. Only one mutation or replay can run in a session. Long-running jobs publish a bounded log view and a separate complete local log. Completed job receipts persist, and failed and cancelled attempts keep their outputs. Verification consults an approved read-only bundle and the frozen verifier.

Bundle discovery is restricted to project results and explicit staging roots. Relative paths resolve inside their approved root, linked paths are rejected, and file types and directories are allowlisted. Cross-origin requests, non-local host names and non-JSON mutating requests are rejected. SVG downloads as an attachment. PNG can render in page. Tables stream pages, and graphs read existing scientific tables with distinct groups and units.

The official launch is unavailable. Heavy dashboard endpoints check for the official CLI process on the local host. For a benchmark use the dedicated frozen checkout, shut down the dashboard and stop dashboard-owned services beforehand.
