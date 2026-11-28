# Reproduction

From a detached checkout of `seminar-rc1` at `132ccb00fdb5b8e23de74c6311f6d23aada715b0`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip --isolated install -r requirements.lock
.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m pytest -q tests/test_policies.py tests/test_policy_differential.py tests/test_trace.py tests/test_simulator.py
.venv\Scripts\python.exe -m compileall -q src measure scripts
.venv\Scripts\python.exe -m measure reproduce --profile core --dry-run
```

For the blocked suite, install exactly CPython 3.12.5 and start Docker Desktop's Linux engine before following README and `docs/QA_RUNBOOK.md`. Use a unique Compose project and port. Do not run the official core benchmark.
