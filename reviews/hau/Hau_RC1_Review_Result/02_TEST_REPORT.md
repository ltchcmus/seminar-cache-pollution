# Test report

## Executed

| Check | Result | Evidence |
| --- | --- | --- |
| Locked install, editable install, `pip check`, imports | PASS | command record in `06_REPRODUCTION.md` |
| Policy, policy differential, trace and simulator tests | PASS: 412 tests | `evidence/unit-core.xml` |
| Compile source/measure/scripts | PASS | command record in `06_REPRODUCTION.md` |
| `measure reproduce --profile core --dry-run` | PASS: 380 planned runs, 21,840,000 requests | command record in `06_REPRODUCTION.md` |
| Wider selected test invocation | BLOCKED by exact-Python guard: 463 passed, 4 failed, 29 errors | `08_COVERAGE_GAPS.md` |

## Not executed

No PostgreSQL service, HTTP API, dataset preparation, fault injection, SQL-side verification, four DB parity cases, 8-run QA pilot, or official benchmark was executed. The official benchmark was deliberately not run.
