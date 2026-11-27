# Dataset specification — S0, acquisition pending

Source: Twitter, Anonymized Cache Request Traces from Twitter Production, https://github.com/twitter/cache-trace . License CC BY 4.0 reported by Thịnh's Kit handoff; external license/source availability not reverified in S0. Attribute source and transformations when data is acquired. These are derived immutable GET/GETS workloads, not a replay of production writes, TTL or hit outcomes.

Pinned source commit: `1c503676d6972d4394a360e09162149a6c00f516`.
For each source hash exactly bytes 0–8388607 inclusive (8,388,608 bytes = 8 MiB), including any incomplete final row. Discard an incomplete row only after computing raw-prefix hash and checking its boundary.

| Role | File and exact URL | Reported raw-prefix SHA256 |
|---|---|---|
| Primary SIM + PostgreSQL | [cluster052](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/samples/2020Mar/cluster052) | `52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392` |
| Secondary SIM | [cluster017](https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/samples/2020Mar/cluster017) | `5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495` |

Format reported: UTF-8, headerless CSV, timestamp seconds, anonymized key, key size, value size, client ID, operation, TTL. Preserve source order including timestamp inversions; GET/GETS only. Canonical per-key size first positive value, else 1024 with missing flag. Core effective payload 1024; raw canonical sizes preserved in normalized data. SIM base prefix 60k kept reads, DB primary base prefix 12k, with distinct budget calculation on each base slice. Full phase definitions remain in scenarios.json.

Handoff reports 178,423 and 226,790 read events respectively in the prefixes; these counts and descriptive profiles in DATASET_HANDOFF.md are **reported evidence, not locally verified**. No prefix, probe script or profile.json is present locally. Acquisition date, actual HTTP status/ETag, locally recomputed prefix/normalized/workload hashes and row counts are pending S2; no manifest with invented values is created.

S2 must acquire exact bounded ranges or accept Thịnh's accessible files, recompute SHA256, log bytes/status and reject mismatches. If HTTP 200, stop at exactly 8 MiB. Never download full production archives. No fallback to another cluster or source without approved scope change. Offline preparation must fail explicitly if required cached inputs are missing. Store downloaded source outside Git (`data/raw/` or `data/downloads/`); keep reproducible provenance and bounded licensed artifacts as appropriate.
