# Official benchmark runbook for F2–F4

Công owns release preparation, measurement and verification. F1.5 tests candidate `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6`. Its source fingerprint is `9244d9de217d84295fb11c3715b794275321dde51285ee23d95dc4103270a483`, SHA256 over the canonical JSON map of 27 source file digests. Use the per-file hashes and lock digest in [the source receipt](evidence/f1_5/identity.json) to establish release equivalence. F2 must check the authorized merge or fast-forward against that receipt, including tests and frozen scientific configuration, and record the final commit before creating a new annotated measurement tag. Preserve the existing RC1 tag. Verify the new tag and its peeled commit against the remote before measurement.

## F2 preflight

1. Confirm the publication arrangement with the instructor. Record the approved submission format and storage location. Verify anonymous download access and available disk. Allow at least 20 GB free, with 30 GB preferred for retained attempts and packaging.
2. Use one designated idle host and a clean checkout of the authorized measurement tag. Record Git status, the resolved SHA, source hashes, CPython 3.12.5, all lock versions, `pip check`, host specifications, Docker client/server and Compose, and PostgreSQL version.
3. Prepare and independently verify the pinned inputs using README. Verify the core dry-run against the F1.5 plan. Expect 360 SIM runs and 20 DB runs, five repeats, and 21,840,000 request decisions.
4. Set a fresh `COMPOSE_PROJECT_NAME` and unused loopback `CACHEPOL_DB_PORT` in the same shell used for execution. Use README's ignored local environment setup and Compose health gate. Check that the new volume has no QA rows and that deterministic seeding uses the same 6,896 keys across DB runs. Keep smoke, manual HTTP traffic and regression tests on separate resources.
5. Choose a new output directory in ignored staging or outside the checkout. Keep console logs in ignored staging too. A new directory under tracked `results/` would dirty the checkout before the evaluator captures its identity and fail the official clean-source check. Copy the verified bundle to its publication path after validation and check the copy against the original inventory.

## F3 execution

The command below is for the separately authorized official measurement.

```powershell
.venv/Scripts/python.exe -m measure reproduce --profile core --purpose official --offline --data-dir data --output data/s7-development/official-staging/OFFICIAL_ID
```

Keep other load off the host. The CLI schedules the full matrix in immutable paired order and performs evaluation. Preserve all raw decisions, the run receipts, any failure markers and partial evidence. There is no automatic resume. After a failure, investigate the cause, preserve the attempt, check candidate and environment identity, and start the complete matrix in a new root. Keep attempts separate and record why a run set was accepted. Never overwrite, cherry-pick runs or splice roots.

## F4 verification and independent audit

```powershell
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope raw
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope completed
.venv/Scripts/python.exe -m measure verify --results data/s7-development/official-staging/OFFICIAL_ID --profile core --scope official
```

Require the full official gate, then independently audit workload IDs and repeats, HIT/MISS accounting, actual database SELECTs versus modeled reads, pairing, five-repeat medians and IQR, recovery controls and censoring, claims and figures. Preserve unfavorable, neutral and favorable outcomes. For an independent regeneration, copy raw and manifests into a new ignored root, exclude the completed evaluation receipt, and run `python -m measure aggregate --results NEW_ROOT --profile core` from the same clean release source. Compare deterministic outputs and verify the complete inventory. Keep the original measurement evidence immutable. Keep every request-level record and verify stored and logical hashes through publication. See [publication feasibility](PUBLICATION_FEASIBILITY.md).
