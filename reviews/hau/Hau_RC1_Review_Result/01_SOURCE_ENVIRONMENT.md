# Source and environment

## Source identity

- Origin: `https://github.com/ltchcmus/seminar-cache-pollution.git`
- Fetched `origin/main`: `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d`
- Annotated tag `seminar-rc1`, peeled: `132ccb00fdb5b8e23de74c6311f6d23aada715b0`
- RC1 worktree: detached and clean before testing.
- QA branch is based on `origin/main`; testing was performed from the detached RC1 worktree.

## Environment

- OS: Windows (PowerShell host).
- Required Python: CPython 3.12.5.
- Available Python used for limited checks: CPython 3.12.10.
- Docker Compose client: v5.0.2; Docker Linux engine was not available.
- Dependency check: `pip check` reported no broken requirements.

The release's own guard rejects workload preparation on 3.12.10, so this host is unsuitable for reproducible workload/execution testing.
