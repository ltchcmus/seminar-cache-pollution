# Fresh clone reproducibility

The Windows validation checkout used a path containing spaces, a full HTTPS clone of `fix/rc1-qa-findings` and candidate `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6`. The origin was `https://github.com/ltchcmus/seminar-cache-pollution.git`. A remote ref query also succeeded with terminal prompts, credential helpers and configured extra headers disabled. The clone inherited no data cache, virtual environment or PostgreSQL volume from the main working tree.

```powershell
git clone --branch fix/rc1-qa-findings https://github.com/ltchcmus/seminar-cache-pollution.git 'f15 fresh public clone'
py -3.12 -m venv .venv
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -m pip --isolated install -r requirements.lock
.venv/Scripts/python.exe -m pip install -e . --no-deps --no-build-isolation
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m measure prepare
.venv/Scripts/python.exe scripts/verify_prepared_data.py --data-dir data --output data/s7-development/f15-prepared-audit.json
.venv/Scripts/python.exe -m measure prepare --offline
.venv/Scripts/python.exe -m measure reproduce --profile core --dry-run
```

CPython 3.12.5 installed all 47 locked entries into the new environment, plus the editable project. Pip reported no broken requirements. Its wheel download cache was available. The installed versions and lock fingerprint are in [dependencies.json](evidence/f1_5/dependencies.json).

Both freshly retrieved Twitter prefixes are 8,388,608 bytes and passed their pinned SHA256 checks on source commit `1c503676d6972d4394a360e09162149a6c00f516`. The input audit checks 26 descriptors, ten workload files, three normalized bases, effective budgets and matched controls. The independent tests verify original source order, filtering, canonical byte hashes and scan positions. An offline preparation on the new acquisition succeeded. See [input-audit.json](evidence/f1_5/input-audit.json).

Docker client/server 29.6.1 and Compose v5.3.0 responded. QA used `cachepol-f15-qa` on port 55443 with a newly created volume. `scripts/local_db.py init-env`, `docker compose config --quiet`, `docker compose up -d --wait postgres`, `scripts/local_db.py init` and `scripts/local_db.py health` succeeded. Fixture smoke used real PostgreSQL and HTTP and produced actual SELECT totals 6/6/5 for the original and 2/8/2 for the counterexample. The separate pilot projects used new volumes and loopback ports 55444 and 55445.

Fresh checkout line-ending normalization changed the raw byte digest of two F1.4 test files. Both match the candidate Git blobs and the prior working files after CRLF normalization. Production source hashes match F1.4. All 142 historical RC1 pilot files match the original tag by SHA256. [Preflight](evidence/f1_5/preflight.json) · [RC1 checksums](evidence/f1_5/historical-rc1-sha256.json)

The QA, regression-pilot and final-pilot PostgreSQL containers were stopped and their volumes retained. The main repository holds the complete pilot and the retained evidence inventory. A tool policy rejected the attempt to remove the temporary clone recursively, so the clone remains a disposable validation checkout. The main repository remains the authoritative workspace.
