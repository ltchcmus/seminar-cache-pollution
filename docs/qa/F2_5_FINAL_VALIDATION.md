# F2.5 final validation

Validated on 2026-11-29 from the authoritative repository, on feat/research-visualization. PR #4 integrates the supplementary viewer into main. The owner authorized a history-preserving merge after passing validation.

## Corrections

- JSON serialization escapes HTML delimiters using JSON Unicode escapes. A regression checks exact decoded labels, signed numerical values and missing values.
- Recovery requests remain selectable when all observations are censored. A regression checks the empty recovered-only distribution.
- README status points to the current main workflow and links chart regeneration instructions.

## Executed checks

- python -m unittest dashboard.tests.test_dashboard visualization.test_visualization passed 24 tests in 1.263 seconds.
- DASHBOARD_URL set to the owned local server, followed by node dashboard/tests/browser.mjs --visualization-only, passed bundle selection, single-capacity DB fallback, paired relative chart, PNG attachment download and mobile layout.
- Existing export audit passed 88 charts, 176 PNG/SVG files and 556 source-row references. PNG dimensions and SVG XML parsed correctly.
- All 142 RC1 and 142 F1.5 pilot files match their archived byte counts and SHA256 inventories.
- README, dashboard guide, chart audit and both handoff documents have valid local file links.
- PowerShell parsed reproduce.ps1 successfully. Its content matches pre-integration main. Measurement source, configuration, lock and orchestration match seminar-v1.0.0.
- git diff --check and JavaScript syntax checks passed.

The JSON correction received a successful SonarCloud analysis on b8cd304. Final-head analysis is checked before merging. Additional Sonar maintainability suggestions do not fail its quality gate.

## Team delivery

Start the dashboard from the latest main with .venv/Scripts/python.exe -m dashboard.server after installing the locked environment described in README.

Hậu uses .\reproduce.ps1 -ConfirmOfficial from a fresh main clone after execution authorization. Thịnh follows THINH_OFFICIAL_BENCHMARK_HANDOFF.md using the original CLI from seminar-v1.0.0. Both prepare pinned sources online and publish complete evidence on their assigned branches. The two machine samples retain separate identities.

The current execution authorization remains HOLD_PENDING_PUBLICATION_CONFIRMATION. Official visualization compatibility awaits actual official evidence. The full launcher and official experiment have execution requirements beyond this lightweight integration audit.

The supplied Google Drive URL is in README. A local data.zip exists, but its identity as the uploaded archive is unconfirmed, so the published SHA256 remains pending.
