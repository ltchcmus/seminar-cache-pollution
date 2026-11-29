# Presentation numbers

Canonical PostgreSQL results for cluster052 at 5% capacity. Five repeats per cell. Values show median [min–max], IQR and claim ID. The ranges and IQR describe repeat spread.

| Metric | 0% LRU | 0% Two-hit | 25% LRU | 25% Two-hit |
|---|---:|---:|---:|---:|
| Hit rate (%) | 26.20 [26.20–26.20] · IQR 0.00 (OBS00019) | 23.19 [23.19–23.19] · IQR 0.00 (OBS00060) | 24.12 [24.12–24.12] · IQR 0.00 (OBS00101) | 21.79 [21.79–21.79] · IQR 0.00 (OBS00142) |
| Miss rate (%) | 73.80 [73.80–73.80] · IQR 0.00 (OBS00028) | 76.81 [76.81–76.81] · IQR 0.00 (OBS00069) | 75.88 [75.88–75.88] · IQR 0.00 (OBS00110) | 78.21 [78.21–78.21] · IQR 0.00 (OBS00151) |
| Actual SELECT attempts | 7,380 [7,380–7,380] · IQR 0 (OBS00007) | 7,681 [7,681–7,681] · IQR 0 (OBS00048) | 7,588 [7,588–7,588] · IQR 0 (OBS00089) | 7,821 [7,821–7,821] · IQR 0 (OBS00130) |
| SELECT attempts per 1,000 | 738.0 [738.0–738.0] · IQR 0.0 (OBS00008) | 768.1 [768.1–768.1] · IQR 0.0 (OBS00049) | 758.8 [758.8–758.8] · IQR 0.0 (OBS00090) | 782.1 [782.1–782.1] · IQR 0.0 (OBS00131) |
| HTTP p50 (ms) | 5.3105 [5.2920–5.5714] · IQR 0.2563 (OBS00024) | 5.4427 [5.3361–5.5245] · IQR 0.1304 (OBS00065) | 5.3091 [5.2825–5.5363] · IQR 0.0283 (OBS00106) | 5.3568 [5.2920–5.5284] · IQR 0.0373 (OBS00147) |
| HTTP p95 (ms) | 6.9920 [6.7013–7.0385] · IQR 0.1578 (OBS00025) | 7.0567 [6.8065–7.3825] · IQR 0.1983 (OBS00066) | 6.9606 [6.8425–7.1854] · IQR 0.1994 (OBS00107) | 6.9920 [6.8044–7.4708] · IQR 0.1575 (OBS00148) |
| HTTP p99 (ms) | 8.6624 [8.5342–8.8620] · IQR 0.0088 (OBS00026) | 8.8812 [8.6111–9.4025] · IQR 0.4830 (OBS00067) | 8.7484 [8.4173–8.8623] · IQR 0.3398 (OBS00108) | 8.8760 [8.6779–9.2647] · IQR 0.2670 (OBS00149) |
| Throughput (requests/s) | 187.65 [181.95–190.39] · IQR 8.05 (OBS00041) | 182.68 [179.89–187.00] · IQR 3.13 (OBS00082) | 186.78 [182.19–189.73] · IQR 3.64 (OBS00123) | 184.96 [180.98–187.93] · IQR 5.67 (OBS00164) |
| Closing resident bytes | 359,538 [359,538–359,538] · IQR 0 (OBS00038) | 323,487 [323,487–323,487] · IQR 0 (OBS00079) | 359,538 [359,538–359,538] · IQR 0 (OBS00120) | 323,487 [323,487–323,487] · IQR 0 (OBS00161) |
| Closing ghost bytes | 0 [0–0] · IQR 0 (OBS00015) | 36,009 [36,009–36,009] · IQR 0 (OBS00056) | 0 [0–0] · IQR 0 (OBS00097) | 36,009 [36,009–36,009] · IQR 0 (OBS00138) |
| Measured peak logical bytes | 360,473 [360,473–360,473] · IQR 0 (OBS00027) | 359,706 [359,706–359,706] · IQR 0 (OBS00068) | 360,473 [360,473–360,473] · IQR 0 (OBS00109) | 359,718 [359,718–359,718] · IQR 0 (OBS00150) |
| End-scan hot retention (%) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00023) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00064) | 54.55 [54.55–54.55] · IQR 0.00 (OBS00105) | 84.62 [84.62–84.62] · IQR 0.00 (OBS00146) |
| End-post hot retention (%) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00021) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00062) | 63.64 [63.64–63.64] · IQR 0.00 (OBS00103) | 69.23 [69.23–69.23] · IQR 0.00 (OBS00144) |
| Recovery length (post requests) | 600 [600–600] · IQR 0 (OBS00034) | 600 [600–600] · IQR 0 (OBS00075) | 800 [800–800] · IQR 0 (OBS00116) | 1,200 [1,200–1,200] · IQR 0 (OBS00157) |

### Matched policy effects

| Metric and unit | Zero scan Δ | 25% scan Δ |
|---|---:|---:|
| SELECTs per 1,000 | 30.1 [30.1–30.1] · IQR 0.0 (OBS03145) | 23.3 [23.3–23.3] · IQR 0.0 (OBS03309) |
| SELECTs relative (%) | 4.08 [4.08–4.08] · IQR 0.00 (OBS03147) | 3.07 [3.07–3.07] · IQR 0.00 (OBS03311) |
| HTTP p95 (ms) | 0.0806 [-0.1855–0.6812] · IQR 0.1029 (OBS03213) | -0.0025 [-0.1776–0.4186] · IQR 0.0695 (OBS03377) |
| Throughput (requests/s) | -6.50 [-10.41–4.75] · IQR 10.05 (OBS03277) | -2.97 [-5.69–2.77] · IQR 3.31 (OBS03441) |
| Hot retention (percentage points) | 5.59 [5.59–5.59] · IQR 0.00 (OBS03206) | 30.07 [30.07–30.07] · IQR 0.00 (OBS03370) |
| Recovery length (post requests) | 0 [0–0] · IQR 0 (OBS03249) | 400 [400–400] · IQR 0 (OBS03413) |

## Simulation display table

Two-hit minus LRU modeled reads per 1,000 measured requests. Negative favors two-hit. Five repeats per cell gave zero min–max spread and zero IQR.

| Trace | Capacity | 0% scan | 10% scan | 25% scan | 50% scan |
|---|---:|---:|---:|---:|---:|
| cluster017 | 1% | -96.74 (OBS03729) | -97.38 (OBS04057) | -97.14 (OBS04385) | -93.90 (OBS04713) |
| cluster017 | 5% | -72.98 (OBS05041) | -75.52 (OBS05369) | -77.28 (OBS05697) | -77.28 (OBS06025) |
| cluster017 | 10% | -61.50 (OBS06353) | -66.14 (OBS06681) | -69.56 (OBS07009) | -72.10 (OBS07337) |
| cluster052 | 1% | +22.96 (OBS07665) | +20.14 (OBS07993) | +17.84 (OBS08321) | +14.46 (OBS08649) |
| cluster052 | 5% | +67.62 (OBS08977) | +62.90 (OBS09305) | +56.24 (OBS09633) | +49.36 (OBS09961) |
| cluster052 | 10% | +75.20 (OBS10289) | +69.92 (OBS10617) | +63.76 (OBS10945) | +55.66 (OBS11273) |

See CLAIMS_INDEX.md for source locations and F4_SCIENTIFIC_ANALYSIS.md for all SIM policy medians and interpretation.
