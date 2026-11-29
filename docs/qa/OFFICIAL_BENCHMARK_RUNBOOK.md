# Official benchmark runbook for F2–F4

Công owns release preparation. Thịnh owns F3 measurement and F4 scientific analysis. Use annotated tag `seminar-v1.0.0` and the peeled measurement SHA in the [release manifest](RELEASE_MANIFEST.json). The source fingerprint is `9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483`, SHA256 over the canonical JSON map of 27 production file digests. Use the tag for measurement and later verification. Later publication or documentation commits retain the original measurement SHA in records and claims.

GitHub verification resolved the tag to `229d327f4a4653891805eb81c3e95fc902a2afc4`. Use that exact SHA when checking the detached checkout. The tag checkout contains the same runbook and the tag resolver. This post-tag metadata records the explicit SHA.

## F2 preflight

1. Confirm the publication arrangement with the instructor. Record the approved submission format and storage location. Verify anonymous download access and available disk. Allow at least 20 GB free, with 30 GB preferred for retained attempts and packaging.
2. Use one designated idle host and a clean detached checkout of the measurement tag. Record Git status, resolved SHA, source hashes, CPython 3.12.5, all lock versions, `pip check`, host specifications, power profile, active workload, Docker client/server and Compose, and PostgreSQL version.
3. Prepare and independently verify the pinned inputs using README. Verify the core dry-run against the F1.5 plan. Expect 360 SIM runs and 20 DB runs, five repeats, and 21,840,000 request decisions.
4. Set a fresh `COMPOSE_PROJECT_NAME` and unused loopback `CACHEPOL_DB_PORT` in the same shell used for execution. Use README's ignored local environment setup and Compose health gate. Check that the new volume has no QA rows and that deterministic seeding uses the same 6,896 keys across DB runs. Keep smoke, manual HTTP traffic and regression tests on separate resources.
5. Choose a new output directory in ignored staging or outside the checkout. Keep console logs in ignored staging too. A new directory under tracked `results/` would dirty the checkout before the evaluator captures its identity and fail the official clean-source check. Copy the verified bundle to its publication path after validation and check the copy against the original inventory.

## F3 execution

Thịnh uses the [canonical tagged CLI handoff](THINH_OFFICIAL_BENCHMARK_HANDOFF.md). Hậu uses the [one-command Windows launcher](HAU_REPRODUCTION_HANDOFF.md) for independent reproduction. The launcher's full execution has yet to be verified. The manual steps below describe the same frozen CLI.

Use a fresh clone or the clean authoritative checkout. Run the following setup and compare the resolved commit to the release manifest. Complete any fresh input acquisition before the offline preflight. Keep the Compose environment variables in this shell and choose a new project and an available port.

```powershell
git fetch origin tag seminar-v1.0.0
git checkout --detach seminar-v1.0.0
git rev-parse 'seminar-v1.0.0^{commit}'
git status --porcelain
py -3.12 -m venv .venv
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -m pip --isolated install -r requirements.lock
.venv/Scripts/python.exe -m pip install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m measure prepare
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --output data/s7-development/f3-inputs.json
$env:COMPOSE_PROJECT_NAME = 'cachepol-f3-official-01'
$env:CACHEPOL_DB_PORT = '55447'
if (!(Test-Path -LiteralPath .env)) { .venv/Scripts/python.exe scripts/local_db.py init-env }
docker compose config --quiet
docker compose up -d --wait postgres
.venv/Scripts/python.exe scripts/local_db.py init
.venv/Scripts/python.exe scripts/local_db.py health
.venv/Scripts/python.exe scripts/local_db.py seed
.venv/Scripts/python.exe scripts/local_db.py seed
.venv/Scripts/python.exe docs/qa/evidence/f1_5/audit_postgres.py
.venv/Scripts/python.exe scripts/local_db.py prewarm
.venv/Scripts/python.exe scripts/local_db.py prewarm
.venv/Scripts/python.exe -m measure reproduce --profile core --purpose official --offline --data-dir data --output data/s7-development/official-staging/OFFICIAL_ID --dry-run
```

Verify 6,896 seeded rows with 1,024 bytes per payload, zero new rows on the second seed and equal prewarm digests. Compare the dry-run with the F2 canonical plan. Check that the chosen output root is absent and `git status --porcelain` is empty immediately before measurement.

The command below is for the separately authorized official measurement.

```powershell
.venv/Scripts/python.exe -m measure reproduce --profile core --purpose official --offline --data-dir data --output data/s7-development/official-staging/OFFICIAL_ID
```

Keep other load off the host. The CLI schedules the full matrix in immutable paired order and performs evaluation. Preserve all raw decisions, the run receipts, any failure markers and partial evidence. There is no automatic resume. After a failure, investigate the cause, preserve the attempt, check candidate and environment identity, and start the complete matrix in a new root. Keep attempts separate and record why a run set was accepted. Never overwrite, cherry-pick runs or splice roots.

Expect progress JSON per completed run, SIM first and DB second. Capture the CLI exit and verify execution and evaluation receipts. Use Ctrl+C for a controlled interruption and preserve the partial root even if the process terminates before it can write a receipt. Keep seeds and attempt logs separate and record observed failure markers.

## F4 verification and independent audit

```powershell
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope raw
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope completed
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope official
```

Require the full official gate, then independently audit workload IDs and repeats, HIT/MISS accounting, actual database SELECTs versus modeled reads, pairing, five-repeat medians and IQR, recovery controls and censoring, claims and figures. Preserve unfavorable, neutral and favorable outcomes. For an independent regeneration, copy raw and manifests into a new ignored root, exclude the completed evaluation receipt, and run `python -m measure aggregate --results NEW_ROOT --profile core` from the same clean release source. Compare deterministic outputs and verify the complete inventory. Keep the original measurement evidence immutable. Keep every request-level record and verify stored and logical hashes through publication. See [publication feasibility](PUBLICATION_FEASIBILITY.md).
