# Cross-machine comparison

Both official bundles passed their frozen gate and match the release identity 229d327f4a4653891805eb81c3e95fc902a2afc4. The plan digest is 3b1ab01ac121a29ea4cfd26ad005aa3edd5e62d0cf5bb1101babc9f545732d94. The comparison joined each condition, policy and repeat within the full matrix.

Thịnh session 6e8a3dbaa7038a838c5d67cf08328565. Hậu session e75c5ffa484d70c9e5b59e58acca8527.
Thịnh host Windows-11-10.0.26300-SP0 · AMD64 · 16 logical CPUs · 14.77 GiB RAM.
Hậu host Windows-11-10.0.22631-SP0 · AMD64 · 12 logical CPUs · 23.71 GiB RAM.

Exact equality across 21,840,000 ordered requests and decisions, 13,300 deterministic export values, 11,400 control-window rows, 380 recovery rows and 7,000 deterministic paired summaries.

## DB timings by host

Values are medians [min–max] and IQR across each host's five repeats. Each host contributes its own timing data. Host hardware, OS, scheduling, Docker and power management can influence the observed spread. The two runs do not isolate which environmental factor caused any difference.

| Condition, policy and metric | Thịnh | Hậu |
|---|---:|---:|
| 5% capacity / 0% scan / LRU / HTTP p50 (ms) | 5.3105 [5.2920–5.5714] · IQR 0.2563 | 3.1709 [3.1539–3.3732] · IQR 0.1832 |
| 5% capacity / 0% scan / LRU / HTTP p95 (ms) | 6.9920 [6.7013–7.0385] · IQR 0.1578 | 4.1624 [4.0004–7.0706] · IQR 0.8484 |
| 5% capacity / 0% scan / LRU / HTTP p99 (ms) | 8.6624 [8.5342–8.8620] · IQR 0.0088 | 4.6936 [4.5231–10.0060] · IQR 1.8171 |
| 5% capacity / 0% scan / LRU / Throughput (requests/s) | 187.6456 [181.9480–190.3949] · IQR 8.0500 | 315.6118 [258.8788–319.4637] · IQR 32.4592 |
| 5% capacity / 0% scan / Two-hit / HTTP p50 (ms) | 5.4427 [5.3361–5.5245] · IQR 0.1304 | 3.1929 [3.1811–3.4518] · IQR 0.1608 |
| 5% capacity / 0% scan / Two-hit / HTTP p95 (ms) | 7.0567 [6.8065–7.3825] · IQR 0.1983 | 4.1714 [4.1251–5.4226] · IQR 0.7293 |
| 5% capacity / 0% scan / Two-hit / HTTP p99 (ms) | 8.8812 [8.6111–9.4025] · IQR 0.4830 | 4.8247 [4.7335–7.0937] · IQR 1.4363 |
| 5% capacity / 0% scan / Two-hit / Throughput (requests/s) | 182.6776 [179.8919–187.0004] · IQR 3.1319 | 311.2352 [277.0246–312.2053] · IQR 32.8828 |
| 5% capacity / 25% scan / LRU / HTTP p50 (ms) | 5.3091 [5.2825–5.5363] · IQR 0.0283 | 3.1909 [3.1702–3.3881] · IQR 0.1149 |
| 5% capacity / 25% scan / LRU / HTTP p95 (ms) | 6.9606 [6.8425–7.1854] · IQR 0.1994 | 4.3496 [4.0627–5.3099] · IQR 1.0880 |
| 5% capacity / 25% scan / LRU / HTTP p99 (ms) | 8.7484 [8.4173–8.8623] · IQR 0.3398 | 5.1591 [4.7014–7.6749] · IQR 2.5266 |
| 5% capacity / 25% scan / LRU / Throughput (requests/s) | 186.7841 [182.1872–189.7256] · IQR 3.6425 | 307.5228 [278.5492–315.3206] · IQR 33.1338 |
| 5% capacity / 25% scan / Two-hit / HTTP p50 (ms) | 5.3568 [5.2920–5.5284] · IQR 0.0373 | 3.2067 [3.1552–3.4910] · IQR 0.2862 |
| 5% capacity / 25% scan / Two-hit / HTTP p95 (ms) | 6.9920 [6.8044–7.4708] · IQR 0.1575 | 4.1895 [4.0352–5.4638] · IQR 1.1004 |
| 5% capacity / 25% scan / Two-hit / HTTP p99 (ms) | 8.8760 [8.6779–9.2647] · IQR 0.2670 | 4.7777 [4.5731–7.3037] · IQR 1.9594 |
| 5% capacity / 25% scan / Two-hit / Throughput (requests/s) | 184.9617 [180.9810–187.9331] · IQR 5.6661 | 308.7578 [269.0985–315.1965] · IQR 37.7907 |

Across DB cells, Hậu's median p95 was 2.61–2.89 ms lower and median throughput was 120.7–128.6 requests/s higher. The exact cache decisions and PostgreSQL counts therefore reproduce even though timed performance varies by host.
Thịnh recorded a battery-powered measurement. Hậu's Drive environment report was a draft, so its settings beyond the completed experiment manifest are unavailable for causal attribution.

## DB paired timing differences

Each row summarizes two-hit minus LRU within repeat. The units are milliseconds for latency and requests/s for throughput.

| Condition and metric | Thịnh | Hậu |
|---|---:|---:|
| 0% scan / HTTP p50 (ms) | 0.1322 [-0.2299–0.2325] · IQR 0.3921 | 0.0234 [0.0010–0.0786] · IQR 0.0052 |
| 0% scan / HTTP p95 (ms) | 0.0806 [-0.1855–0.6812] · IQR 0.1029 | -0.0365 [-1.6480–0.1710] · IQR 0.1199 |
| 0% scan / HTTP p99 (ms) | 0.2271 [0.0210–0.7401] · IQR 0.2280 | 0.0886 [-2.9123–0.2104] · IQR 0.4233 |
| 0% scan / Throughput (requests/s) | -6.4958 [-10.4091–4.7494] · IQR 10.0509 | -5.5314 [-7.6768–18.1458] · IQR 2.2529 |
| 25% scan / HTTP p50 (ms) | 0.0520 [-0.1795–0.2193] · IQR 0.0515 | 0.0365 [-0.0357–0.1828] · IQR 0.0914 |
| 25% scan / HTTP p95 (ms) | -0.0025 [-0.1776–0.4186] · IQR 0.0695 | 0.0625 [-0.3144–0.2809] · IQR 0.1789 |
| 25% scan / HTTP p99 (ms) | 0.3461 [-0.0348–0.4243] · IQR 0.1148 | 0.0098 [-0.9716–0.0763] · IQR 0.6290 |
| 25% scan / Throughput (requests/s) | -2.9668 [-5.6914–2.7744] · IQR 3.3096 | -5.4781 [-9.4508–7.6737] · IQR 3.5722 |

Hậu’s independent bundle is accessible in the [submitted Drive folder](https://drive.google.com/drive/folders/1u_9lwWpWwF4ILtnwH_Yg65EhTHJT2_gu).

Sources are each bundle's manifests/experiment.json, evaluation/per_run_metrics.csv, evaluation/summary.csv, evaluation/paired_summary.csv, evaluation/recovery.csv and evaluation/phase_windows.csv.
