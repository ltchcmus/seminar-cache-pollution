# Cache Pollution: Does Waiting for a Second Access Reduce Database Reads?

[Watch the Vietnamese seminar on YouTube](https://youtu.be/r0oIe2Wf5qY) · 7 min 57.38 s · Thịnh (23120200), Công (23120222), Hậu (23120252).

**Offline copy.** The submitted archive includes the original [1201.mp4](media/1201.mp4) at 1920 × 1080 with AAC audio. Its 16 viewing cues match the slides visible at the same times on YouTube. SHA-256: `66c4a6adb60811d16fe5b2159a016e81493d275af9c27cc68e6ea0a420d9faa8`.

## Presenter cues

The team confirmed that the recording follows the presenter order and content in the [extended Vietnamese speaking notes](presentations/detailed/notes-15-20min-vi.md) at faster playback. Times mark the start of each presenter’s slide group in the delivered video, rounded up to the next second.

| Video | Presenter | Slides and topic |
|---|---|---|
| [0:00](https://youtu.be/r0oIe2Wf5qY?t=0) | Thịnh | 1–2 · Question and shopping example. |
| [0:46](https://youtu.be/r0oIe2Wf5qY?t=46) | Công | 3–4 · LRU, Two-hit and the cost of a second read. |
| [1:55](https://youtu.be/r0oIe2Wf5qY?t=115) | Hậu | 5–6 · Scan setup and measurement design. |
| [2:59](https://youtu.be/r0oIe2Wf5qY?t=179) | Thịnh | 7–11 · PostgreSQL reads, hot-key retention and recovery. |
| [5:33](https://youtu.be/r0oIe2Wf5qY?t=333) | Công | 12–14 · Simulation, HTTP latency and logical memory. |
| [6:57](https://youtu.be/r0oIe2Wf5qY?t=417) | Hậu | 15 · Actual run receipt and independent reproduction. |
| [7:21](https://youtu.be/r0oIe2Wf5qY?t=441) | Thịnh | 16 · Recommendation. |

## Where to find the evidence

These links point inside each slide as seen in the uploaded video. They are viewing cues, so they may fall a few seconds after the slide transition.

| Video | Slide | On screen |
|---|---:|---|
| [0:00](https://youtu.be/r0oIe2Wf5qY?t=0) | 1 | Research question and team. |
| [0:25](https://youtu.be/r0oIe2Wf5qY?t=25) | 2 | A and B are resident before two one-off requests. |
| [0:55](https://youtu.be/r0oIe2Wf5qY?t=55) | 3 | Warm-cache example: four reads with LRU, two with Two-hit. |
| [1:30](https://youtu.be/r0oIe2Wf5qY?t=90) | 4 | Cold-cache counterexample: the second access still costs a read. |
| [2:00](https://youtu.be/r0oIe2Wf5qY?t=120) | 5 | Scan replacement and the 0% control. |
| [2:35](https://youtu.be/r0oIe2Wf5qY?t=155) | 6 | 360 simulated runs and 20 PostgreSQL runs. |
| [3:10](https://youtu.be/r0oIe2Wf5qY?t=190) | 7 | 7,588 versus 7,821 actual SELECTs in 10,000 measured requests. All five pairs agree. |
| [3:45](https://youtu.be/r0oIe2Wf5qY?t=225) | 8 | The 0% and 25% comparisons distinguish the scan penalty from total reads. |
| [4:15](https://youtu.be/r0oIe2Wf5qY?t=255) | 9 | 226 of the 233 extra reads occurred after the scan. |
| [4:45](https://youtu.be/r0oIe2Wf5qY?t=285) | 10 | Hot-key retention uses each policy’s own starting set. |
| [5:10](https://youtu.be/r0oIe2Wf5qY?t=310) | 11 | Post-scan recovery took 800 versus 1,200 requests. |
| [5:40](https://youtu.be/r0oIe2Wf5qY?t=340) | 12 | At 5% capacity and 25% scan the modeled effect changes sign across traces. |
| [6:05](https://youtu.be/r0oIe2Wf5qY?t=365) | 13 | The five paired HTTP p95 differences span zero. |
| [6:30](https://youtu.be/r0oIe2Wf5qY?t=390) | 14 | Both policies share a 360,473-byte budget. Two-hit spends part on key markers. |
| [7:05](https://youtu.be/r0oIe2Wf5qY?t=425) | 15 | Run 379: 9,452 misses including warmup and 7,821 measured SELECTs. Compare with the run receipt. |
| [7:30](https://youtu.be/r0oIe2Wf5qY?t=450) | 16 | Recommendation for cluster052 and the remaining PostgreSQL test for cluster017. |

The [run receipt](results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/execution.txt) records 12,000 requests in run 379. The [verified results](results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/PRESENTATION_NUMBERS.md) report the 10,000-request measurement interval after warmup. The [independent data folder](https://drive.google.com/drive/folders/13dNrWpnBQTWEtm7_fdnPy5PfeNmELDg3) and [cross-machine comparison](results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/CROSS_MACHINE_COMPARISON.md) provide the second set of results.

[Slides for projection](slides.pdf) · [Editable PowerPoint](presentations/detailed/slides.pptx) · [8-minute script](presentations/detailed/notes-8min-vi.md) · [Extended script](presentations/detailed/notes-15-20min-vi.md) · [Report](REPORT.md)
