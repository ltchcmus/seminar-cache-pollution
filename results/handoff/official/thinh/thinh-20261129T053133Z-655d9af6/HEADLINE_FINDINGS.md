# Headline findings

**Two-hit preserved more hot keys and issued more SQL reads in the canonical PostgreSQL case.** At 25% scan and 5% total capacity, LRU issued 758.8 SELECTs per 1,000 requests and two-hit issued 782.1. The five paired runs all showed +23.3 (+3.07%). LRU also led in the zero-scan condition, with a paired difference of +30.1 SELECTs per 1,000 for two-hit. OBS00090 · OBS00131 · OBS03309 · OBS03311 · OBS03145.

**The modeled read effect had opposite signs on the two traces.** Two-hit improved every one of the 12 cluster017 cells and worsened every one of the 12 cluster052 cells. The paired median ranged from −97.38 to +75.20 modeled reads per 1,000. See the 24 cell references in PRESENTATION_NUMBERS.md and the extremes OBS04057 and OBS10289.

**Retention and recovery gave different results.** At the 25% DB scan boundary, LRU retained 54.55% of its pre-cached hot subset and two-hit retained 84.62% of its own subset. All five repeats recovered for each policy. Median recovery was 800 and 1,200 post requests respectively. OBS00105 · OBS00146 · OBS00116 · OBS00157.

**The measured p95 effect was near zero at 25% scan.** The median paired difference was −0.0025 ms, with repeat differences spanning −0.1776 to +0.4186 ms and IQR 0.0695 ms. This is mixed evidence for a timing advantage. OBS03377.
