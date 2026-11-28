# S6 development evidence

DEVELOPMENT ONLY. Four historical S5 full PostgreSQL/HTTP parity runs, two scan fractions and two policies, repeat 1. This copy preserves original raw bytes/provenance; it is not four new executions or official results. The collection manifest lists original paths and content hashes. Pinned source attribution and transformations: docs/DATASET.md, docs/WORKLOAD.md.

From the repository root, after installing the pinned environment:

```text
python -m measure verify --results results/development/s6-db-parity --profile development
```

No running PostgreSQL or private download is needed to inspect these already measured raw artifacts. Default core verification intentionally rejects this collection. Original local evidence remains retained. The five-repeat SIM development set is separately retained under data/s6-development; compact exports/hashes are under docs/s6. Do not pool different source epochs or promote these observations to research findings.
