# Release and environment

| Item | Observed value |
|---|---|
| Origin | https://github.com/ltchcmus/seminar-cache-pollution.git |
| RC1 annotated tag / peeled commit | `6c1ec09014d5aae3c2a14c5c453efe16df6d37d4` / `132ccb00fdb5b8e23de74c6311f6d23aada715b0` |
| Fetched main / branch base | `1702241aaeb4f839ea8be7bf2d3b1bee9686c18d` |
| Historical full-test source | `0ede4621b0df8d2b042706fe6dc742c97f7bbc52`, verified ancestor |
| Windows | Build 26300, x64. Source log includes the OS-reported product string. |
| Python / dependencies | CPython 3.12.5, new venv, release lock, editable install, pip check clean. See `evidence/lock.log` and `evidence/config-hashes.json`. |
| Docker Engine / Compose | 29.1.3 / v5.0.0-desktop.1. Linux PostgreSQL 16.15 from the pinned digest in `evidence/postgres-image.txt`. |
| QA project / port | `cachepol-thinh-rc1-qa` / 55591 |
| Pilot project / port | `cachepol-thinh-rc1-pilot` / 55592 |
| Alternate platform | Linux CPython 3.12.5 container for independent offline regeneration; WSL Ubuntu 22.04 for a separate hash check. |

Git differences from the historical test commit through RC1 and from RC1 through main contain only S7 documentation, AI log and evidence records. `evidence/source.txt` lists every changed path. The evidence branch is separate from the detached source clone. SHA256 values for lock, schemas, datasets and config are in `evidence/config-hashes.json`. Named-volume contents and ignored credentials stay local. Both owned PostgreSQL services were stopped after use.

The initial optional runtime bootstrap through pip/uv failed because the host combined user and target installation. The versioned Windows Python NuGet distribution supplied the exact interpreter. One Linux archive attempt failed before testing due to an incorrect schema directory in the review command. The corrected offline regeneration is recorded separately.
