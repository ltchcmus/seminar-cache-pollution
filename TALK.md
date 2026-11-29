# Seminar recording

[Watch the Vietnamese seminar on YouTube](https://youtu.be/vQM5GNsxbcs) · 4 min 38 s

**Cache Pollution: Can Caching More Make Your Database Slower?**

Thịnh (23120200), Công (23120222), Hậu (23120252). This recording uses synthetic Vietnamese narration throughout. The team’s research contributions are documented in the [official handoff](results/handoff/official/thinh/thinh-20261129T053133Z-655d9af6/OFFICIAL_RESULTS_INDEX.md).

| Start | What to check |
|---|---|
| [0:00](https://youtu.be/vQM5GNsxbcs?t=0) | Shopping example and research question. |
| [0:28](https://youtu.be/vQM5GNsxbcs?t=28) | Three requests for the same key explain the second miss and admission. |
| [0:58](https://youtu.be/vQM5GNsxbcs?t=58) | Equal total logical capacity. Two-hit reserves 10% for markers. |
| [1:20](https://youtu.be/vQM5GNsxbcs?t=80) | Controlled scan replacement, serial replay and five repeats. |
| [1:51](https://youtu.be/vQM5GNsxbcs?t=111) | Actual final-run log fields and official verification. |
| [2:05](https://youtu.be/vQM5GNsxbcs?t=125) | PostgreSQL SELECT rate, zero-scan control and 25% scan result. All five repeats agreed. Claims OBS00090, OBS00131 and OBS03309. |
| [2:47](https://youtu.be/vQM5GNsxbcs?t=167) | Two trace clusters give opposite modeled read effects. |
| [3:13](https://youtu.be/vQM5GNsxbcs?t=193) | Hot-key retention and 800 versus 1,200 post-scan requests to recover. |
| [3:44](https://youtu.be/vQM5GNsxbcs?t=224) | Paired HTTP p95 differences span zero. |
| [4:10](https://youtu.be/vQM5GNsxbcs?t=250) | Workload-specific recommendation and independent reproduction. |

[Slides](slides.pdf) · [MP4](media/cache-pollution-vi.mp4) · [Vietnamese captions](media/cache-pollution-vi.srt) · [Report](REPORT.md)

On 29 November 2026, the YouTube watch page returned playable status and a stream length of 278 seconds without a signed-in session. Chapter times are rounded from the included master recording.
