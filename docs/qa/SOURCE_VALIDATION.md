# Primary source validation

Accessed 2026-11-29 Asia/Saigon using the web tool. These sources support methodology and API descriptions. They do not validate our experimental outcomes.

| Source | Exact reference | Supported fact and limit |
| --- | --- | --- |
| Twitter cache traces, Yang/Yue/Vinayak, pinned repository | https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/README.md | Seven-column request format, operation types and sample clusters in one March 2020 collection. Our bounded prefix subset differs from the full collection. |
| Twitter pinned license | https://raw.githubusercontent.com/twitter/cache-trace/1c503676d6972d4394a360e09162149a6c00f516/LICENSE | CC Attribution 4.0 document retrieved. Prefix README/license byte hashes are also verified locally. |
| PostgreSQL 16, pg_stat_statements | https://www.postgresql.org/docs/16/pgstatstatements.html | Query and database-scoped statement statistics and preload configuration. Failed attempts require separate app/error evidence. |
| Einziger, Friedman, Manes, TinyLFU v2, 2015 | https://arxiv.org/abs/1512.00727v2 | Approximate frequency-based admission differs from this project's exact bounded second-completed-miss rule. |
| Yang et al., FIFO Queues Are All You Need for Cache Eviction, SOSP 2023 | https://pdl.cmu.edu/PDL-FTP/Storage/FIFOqueues-SOSP23_abs.shtml | S3-FIFO uses three static FIFO queues and quick demotion. Our policy is a distinct baseline/proposal. |
| Python statistics | https://docs.python.org/3/library/statistics.html | Inclusive quantile method is documented. Our frozen Type 7 interpolation and nearest-rank per-run percentiles are validated with rational handwritten expectations. The browsed latest docs differ from pinned runtime. |
| libCacheSim project | https://github.com/1a1a11a/libCacheSim | External simulation reference exists, but no compatible pinned execution was established here. |

One attempted older CMU S3-FIFO PDF URL returned an access error. The author/institution abstract supplied accessible primary information. No inaccessible document is claimed as read.
