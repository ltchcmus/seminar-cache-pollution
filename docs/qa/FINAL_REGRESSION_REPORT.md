# Final regression execution

The suite runs from the fresh public clone at `d7fdd5d6144cf68fcce0a93cdab5ce0f327908d6` with CPython 3.12.5, the 47-entry lock and PostgreSQL 16.15. The test environment uses a new project and volume on port 55443. The regression pilot supplies freshly acquired inputs to every independent pilot test. The development bundle used for shared evaluation fixtures was generated in the clone.

The process exited 0. All **874 tests passed in 626.94 seconds**, with zero failures, errors or skips. Pytest reported one Starlette TestClient warning for the pinned `httpx` transport. Real network replay runs through Uvicorn and HTTPX.

The JUnit names account for 22 real service tests, four DB parity tests, 21 runtime QA tests, 60 evaluation completion tests, the maintained 86 reviewer cases and 15 five-repeat and statistical cases.

```powershell
$env:COMPOSE_PROJECT_NAME = 'cachepol-f15-qa'
$env:CACHEPOL_DB_PORT = '55443'
$env:THINH_PILOT = 'data/s7-development/f15 final pilot'
.venv/Scripts/python.exe -m pytest -q -o junit_family=legacy --junitxml=data/s7-development/f15-full.xml --basetemp=data/s7-development/f15-tests
```

The full log and JUnit cover real service and DB integration, four DB-level parity cases, the runtime faults, the scientific oracles, raw corruption and completed evaluation integrity. The final pilot has a separate independent audit with a separate JUnit receipt. [Full log](evidence/f1_5/full-pytest.txt) · [Full JUnit](evidence/f1_5/full-junit.xml) · [Module counts and durations](evidence/f1_5/regression.json) · [Final pilot oracle](evidence/f1_5/oracle-junit.xml)
