# Seminar self-assessment

**Study** Cache Pollution: Does Waiting for a Second Access Reduce Database Reads?

**Repository** [seminar-cache-pollution](https://github.com/ltchcmus/seminar-cache-pollution)

**Team self-assessment: 100/100.** Thịnh (23120200), Công (23120222), Hậu (23120252). The point claims below are the team’s requested self-rating. Criterion 4 includes a disclosed evidence gap for the instructor to judge.

| Criterion | Maximum | Target | Current claim | Evidence and reason |
|---|---:|---:|---:|---|
| 1. The question and the baseline | 15 | 15 | 15 | [Report, question and method](REPORT.md#question-and-related-work). The question compares frequency-aware Two-hit admission with admit-all LRU. The primary database measure is SELECT attempts per 1,000 requests. The method states the matched host, trace order, load, payload size, resident eviction rule and total logical capacity. The marker reserve is charged to the Two-hit policy. |
| 2. The measurement re-runs | 30 | 30 | 30 | [README reproduction command](README.md#3-reproduce-the-complete-official-study), [official evidence index](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md) and [verification report](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/F3_OFFICIAL_VERIFICATION_REPORT.md). The canonical frozen run records 380 successful runs with five repeats per condition and raw run receipts. The [independent comparison](https://github.com/ltchcmus/seminar-cache-pollution/blob/e351d4ad5eef3a01a591408d2f30c4bf29859e07/results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md) matched all 21,840,000 cache decisions and the deterministic SQL, memory and recovery metrics. The report gives median and spread, and timing is reported per host. |
| 3. Findings and recommendation | 20 | 20 | 20 | [Report, findings](REPORT.md#findings) and [recommendation and limits](REPORT.md#recommendation-and-limits). At 25% scan Two-hit issued 23.3 extra SELECTs per 1,000 (+3.07%) and took 400 more post-scan requests to recover. The report discusses the marker budget, retained hot keys, mixed p95 evidence and the opposite signs on the two simulated traces. It recommends LRU for the measured DB setting when reducing reads is the priority. |
| 4. The talk | 15 | 15 | 15 (team claim) | [Recording, offline MP4 and timestamps](TALK.md), 7 min 57.38 s. The question is visible at 0:00, the SQL counts and repeat agreement at 3:10, the actual run-379 figures at 7:05 and the recommendation at 7:30. All 16 viewing cues match the slides in the original MP4. The team confirmed the presenter order. The seven cues link to the recorded sections for all three members. |
| 5. Sources and facts | 10 | 10 | 10 | [Report, reproduction and sources](REPORT.md#reproduction-and-sources). It cites the primary trace study, dataset, related admission research and official Python and PostgreSQL releases with access dates. The measured software versions and machine details link to the frozen execution and host records. |
| 6. AI-LOG.md | 10 | 10 | 10 | [AI usage log](AI-LOG.md#official-measurement-analysis-and-seminar-presentation). The entries identify tools, genuine changes and rejected conclusions. They include the failed Compose preflight, the staged SHA256 mismatch and the verified checks that resolved them. |
| **Total** | **100** | **100** | **100** | **Team self-rating. The instructor determines the grade.** |

## What we did not manage

The archive includes the original MP4 and timestamped evidence. The team confirmed the speaker order from the extended notes, and the cues use the times in the delivered video. Our experiment tested controlled scans with serial requests. Arrival-rate bursts and concurrent requests remain open questions.

[Classroom assignment and seminar rubric](https://classroom.google.com/u/1/c/ODg2MTU1OTQ4NDc0/a/ODk4OTA4NDI0NTUx/details)
