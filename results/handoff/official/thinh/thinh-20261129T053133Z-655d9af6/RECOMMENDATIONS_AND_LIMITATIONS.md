# Recommendations and limitations

## Recommendations

- Keep admit-all LRU for the evaluated cluster052 DB setting when minimizing backend reads is the goal. The higher read rate with two-hit appeared at both tested scan levels. OBS03145 · OBS03309.
- Evaluate two-hit on representative traces before changing the policy for a service. The cluster017 simulator cases give grounds for DB validation. Select against the target objective, such as reads per 1,000, and retain timing and recovery as separate outcome checks. OBS04057.
- When hot retention is a separate service requirement, quantify its benefit alongside resident capacity, read cost and recovery. At 25% DB scan, the higher retention fraction co-occurred with extra SELECTs and later recovery. OBS03369 · OBS03309 · OBS03413.

## Limitations

- Production relevance is bounded by two pinned Twitter trace prefixes. The DB layer tested one trace, one capacity, two scan conditions, serial loopback HTTP and one host.
- Scan pollution uses deterministic replacement by unique requests. This isolates a workload perturbation and cannot represent the full distribution of production scans, object mutations or arrivals.
- The fixed logical-byte model compares the complete policies at equal total budget. It cannot attribute the effect separately to ghost size, the two-miss admission rule, or process memory outside the modeled cache.
- Recovery means three consecutive corresponding post-scan windows reach 95% of the policy's own zero-scan hit rate. Windows are 1,000 requests for SIM and 200 for DB. Retention fractions use policy-specific pre-cached subsets. Retention and recovery can therefore move in different directions.
- Quantiles, ranges and IQR summarize five repeats. Those are descriptive statistics. Timing is host-dependent, and deterministic cache outcomes show zero spread even when latency varies.
- All canonical results come from one verified attempt. The external reproduction retains its own observations and timing statistics.
