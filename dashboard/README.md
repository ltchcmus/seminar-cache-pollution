# Cache Pollution Lab

A local, interactive companion to the Cache Pollution research project. Start from the project root on Windows with Git, CPython 3.12.5 and the existing locked environment installed. Docker Desktop is required for the actual HTTP/PostgreSQL lab, smoke and DB pilots. The UI makes no external browser requests other than research reference links the user opens.

Use `feat/research-dashboard` while PR #3 is open, then use the merged dashboard checkout. `seminar-v1.0.0` contains only the frozen measurement source. Follow the [prepared data guide](../README.md#dataset-and-pre-generated-research-artifacts) to verify and install the optional archive before rescan. The Google Drive download and archive SHA256 are pending.

```powershell
.venv/Scripts/python.exe -m dashboard.server
```

Open <http://127.0.0.1:8765>. Use `--port 8766` if needed. For a fresh environment, install `requirements.lock` and the editable project as described in the [project README](../README.md). The dashboard adds no packages to that environment. Node and Chrome are only needed for browser tests.

The dashboard checks out frozen source in an ignored detached worktree when the first CLI or live action runs. Prepare data online on the Dataset page or import the prepared project cache offline. Keep the Dashboard open while a demo job is active. Stop the owned services using the HTTP lab controls. Dashboard-owned volumes and evidence are retained after stop. Copy a full pilot or future official bundle under `results/` or `data/s7-development/official-staging/`; the Results explorer rescans approved roots and opens the source bundle in place. The F1.5 pilot is auto-discovered if present locally.

Close the dashboard and stop its owned demo services before an authorized official benchmark. The only official mode exposed here is planning, evidence inspection and verification.

The approved full experiment has a separate [one-command Windows launcher](../docs/REPRODUCE.md). It runs from the documentation checkout and provisions its own measurement worktree.

[Feature coverage](FEATURE_COVERAGE.md) · [Vietnamese demo guide](DEMO_GUIDE_VI.md) · [Architecture](ARCHITECTURE.md) · [Limitations](KNOWN_LIMITATIONS.md) · [QA](TEST_REPORT.md)
