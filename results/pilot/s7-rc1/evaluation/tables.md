# verified_development

DEVELOPMENT ONLY — no official conclusions.

|Layer|Scenario|Policy|Metric|Median|Min|Max|IQR|n|Unit|
|---|---|---|---|---:|---:|---:|---:|---:|---|
|db|cluster052-db-c05-s00|lru_all|db_select_attempts_per_1000|738.0|738.0|738.0|0.0|1|reads/1000 requests|
|db|cluster052-db-c05-s00|lru_all|hit_rate|0.262|0.262|0.262|0.0|1|fraction|
|db|cluster052-db-c05-s00|lru_all|latency_p95_ms|7.1168|7.1168|7.1168|0.0|1|ms|
|db|cluster052-db-c05-s00|lru_all|modeled_backend_reads_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|db|cluster052-db-c05-s00|lru_all|recovery_requests|600.0|600|600|0.0|1|post requests|
|db|cluster052-db-c05-s00|lru_twohit|db_select_attempts_per_1000|768.1|768.1|768.1|0.0|1|reads/1000 requests|
|db|cluster052-db-c05-s00|lru_twohit|hit_rate|0.2319|0.2319|0.2319|0.0|1|fraction|
|db|cluster052-db-c05-s00|lru_twohit|latency_p95_ms|7.4111|7.4111|7.4111|0.0|1|ms|
|db|cluster052-db-c05-s00|lru_twohit|modeled_backend_reads_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|db|cluster052-db-c05-s00|lru_twohit|recovery_requests|600.0|600|600|0.0|1|post requests|
|db|cluster052-db-c05-s25|lru_all|db_select_attempts_per_1000|758.8000000000001|758.8000000000001|758.8000000000001|0.0|1|reads/1000 requests|
|db|cluster052-db-c05-s25|lru_all|hit_rate|0.2412|0.2412|0.2412|0.0|1|fraction|
|db|cluster052-db-c05-s25|lru_all|latency_p95_ms|8.2914|8.2914|8.2914|0.0|1|ms|
|db|cluster052-db-c05-s25|lru_all|modeled_backend_reads_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|db|cluster052-db-c05-s25|lru_all|recovery_requests|800.0|800|800|0.0|1|post requests|
|db|cluster052-db-c05-s25|lru_twohit|db_select_attempts_per_1000|782.1|782.1|782.1|0.0|1|reads/1000 requests|
|db|cluster052-db-c05-s25|lru_twohit|hit_rate|0.2179|0.2179|0.2179|0.0|1|fraction|
|db|cluster052-db-c05-s25|lru_twohit|latency_p95_ms|6.2481|6.2481|6.2481|0.0|1|ms|
|db|cluster052-db-c05-s25|lru_twohit|modeled_backend_reads_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|db|cluster052-db-c05-s25|lru_twohit|recovery_requests|1200.0|1200|1200|0.0|1|post requests|
|sim|cluster052-sim-c05-s00|lru_all|db_select_attempts_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|sim|cluster052-sim-c05-s00|lru_all|hit_rate|0.38608|0.38608|0.38608|0.0|1|fraction|
|sim|cluster052-sim-c05-s00|lru_all|latency_p95_ms|unavailable|unavailable|unavailable|unavailable|0|ms|
|sim|cluster052-sim-c05-s00|lru_all|modeled_backend_reads_per_1000|613.9200000000001|613.9200000000001|613.9200000000001|0.0|1|reads/1000 requests|
|sim|cluster052-sim-c05-s00|lru_all|recovery_requests|3000.0|3000|3000|0.0|1|post requests|
|sim|cluster052-sim-c05-s00|lru_twohit|db_select_attempts_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|sim|cluster052-sim-c05-s00|lru_twohit|hit_rate|0.31846|0.31846|0.31846|0.0|1|fraction|
|sim|cluster052-sim-c05-s00|lru_twohit|latency_p95_ms|unavailable|unavailable|unavailable|unavailable|0|ms|
|sim|cluster052-sim-c05-s00|lru_twohit|modeled_backend_reads_per_1000|681.5400000000001|681.5400000000001|681.5400000000001|0.0|1|reads/1000 requests|
|sim|cluster052-sim-c05-s00|lru_twohit|recovery_requests|3000.0|3000|3000|0.0|1|post requests|
|sim|cluster052-sim-c05-s25|lru_all|db_select_attempts_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|sim|cluster052-sim-c05-s25|lru_all|hit_rate|0.3581|0.3581|0.3581|0.0|1|fraction|
|sim|cluster052-sim-c05-s25|lru_all|latency_p95_ms|unavailable|unavailable|unavailable|unavailable|0|ms|
|sim|cluster052-sim-c05-s25|lru_all|modeled_backend_reads_per_1000|641.9|641.9|641.9|0.0|1|reads/1000 requests|
|sim|cluster052-sim-c05-s25|lru_all|recovery_requests|4000.0|4000|4000|0.0|1|post requests|
|sim|cluster052-sim-c05-s25|lru_twohit|db_select_attempts_per_1000|unavailable|unavailable|unavailable|unavailable|0|reads/1000 requests|
|sim|cluster052-sim-c05-s25|lru_twohit|hit_rate|0.30186|0.30186|0.30186|0.0|1|fraction|
|sim|cluster052-sim-c05-s25|lru_twohit|latency_p95_ms|unavailable|unavailable|unavailable|unavailable|0|ms|
|sim|cluster052-sim-c05-s25|lru_twohit|modeled_backend_reads_per_1000|698.14|698.14|698.14|0.0|1|reads/1000 requests|
|sim|cluster052-sim-c05-s25|lru_twohit|recovery_requests|3000.0|3000|3000|0.0|1|post requests|
