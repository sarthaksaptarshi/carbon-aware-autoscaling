# Reproducibility Checklist (revised)

**Paper:** *Carbon-Aware Predictive Autoscaling for Large-Scale Microservices:
Jointly Optimizing Latency SLOs and Operational Carbon* (IEEE SusTech).

Every number, table, and figure is produced by the accompanying code; nothing is
hand-authored. This revision adds boot delay + HPA stabilization, an M/G/1 latency
generalization, non-linear power, a CI-forecast-error model, and a 20-seed
evaluation with 95% confidence intervals.

---

## 1. Data provenance and licenses

The study is a **simulation** driven by two time series. The notebook auto-detects
real open datasets under `/kaggle/input`; otherwise it regenerates a **seeded signal
calibrated to published statistics**. Headline numbers come from the seeded path and
are labelled as such; attach the real datasets to regenerate.

| Role | Open source | License (verified 2026-12) |
|---|---|---|
| Grid carbon intensity | UK National Grid ESO / `carbonintensity.org.uk` | **NESO Open Data Licence** (open) |
| Grid CI (substitute) | Electricity Maps Data Portal | **ODbL** |
| Workload trace | Alibaba Cluster Trace 2018 `machine_usage.cpu_util_percent` | open (academic) |
| Workload (substitute) | Google cluster-data 2019 | **CC-BY** |

Confirm each dataset's license badge before use; the loader scans `/kaggle/input` by
filename/column, so exact slugs are not hard-coded.

## 2. Seeds, determinism, model

- **Seed** `20270115`; **multi-seed** = 20 seeds (load `rng(seed)`, carbon
  `rng(seed+10000)`, CI-forecast noise `rng(seed+777)`). Deterministic, vectorized.
- Horizon `T = 2016` slots (7 days, Δt = 5 min). Load forecaster = ridge, two-step
  (= boot-delay) ahead, MAPE 13.5%. CI-forecast MAPE (controller) = 10%.
- **Model:** M/G/1 latency with service CoV `C_s=1` (→ ρ\* = 0.70); non-linear power
  `α=1`; boot delay `L_b=2` slots; scale-down stabilization `S_d=3` slots.

Main results (20-seed mean ± 95% CI); `CI-wt` = CI-weighted intensity of energy:

| Policy | p95 (ms) | p99 (ms) | SLO-viol (%) | Energy (kWh) | Carbon (kgCO₂e) | CI-wt |
|---|---|---|---|---|---|---|
| Static (peak) | 86.5 ± 2.5 | 134.7 | 0.13 ± 0.03 | 2554 | 801.1 ± 18.6 | 313.6 |
| Reactive HPA | 166.6 ± 1.2 | 362.9 | 3.06 ± 0.09 | 1624 | 506.2 ± 34.3 | 311.7 |
| Predictive | 139.2 ± 1.2 | 234.4 | 1.65 ± 0.10 | 1717 | 535.2 ± 36.6 | 311.7 |
| **Proposed (full)** | 147.6 ± 1.3 | 291.4 | 2.26 ± 0.09 | 1706 | 516.4 ± 35.2 | **302.8** |

Paired headline results: carbon **−3.5% ± 0.1** vs predictive (CI-weighted intensity
−2.9% ± 0.1), **−35.9% ± 3.0** vs static; SLO **−0.80 ± 0.13 pp** (−26%) vs reactive.
CI-forecast sensitivity: 4.9% (0% MAPE) → 3.4% (10%) → 1.8% (30%). Robustness: 3.3%
(α=1.4), 3.5% (C_s=1.5), 3.2% (L_b=4).

## 3. Compute budget (measured)

| Item | Value |
|---|---|
| Hardware | single CPU core (no GPU) |
| **Peak RAM** | ≈ 0.45 GB (well under the 13 GB free tier) |
| **Wall-clock** | ≈ 1–2 min full campaign (20 seeds + sensitivity + Pareto) |
| pip installs | none beyond the Kaggle base image |

Resource hygiene: `usecols`/`dtype` reads, float32 raw storage (math in float64),
vectorized ops, parquet cache (CSV fallback), fixed horizon, seeded tiny forecaster,
per-step wall-clock + peak-RAM prints.

## 4. How to run

**Kaggle:** upload `carbon_aware_autoscaling.ipynb`, optionally attach the datasets,
select a CPU session, Run All; outputs in `/kaggle/working`.

**Locally:** `python3 run_experiment.py` (writes `out/results_mean.csv`,
`out/summary.json`, `out/fig1..5_*.png`).

**Compile the paper (PDF/A-1b):** needs `main.xmpdata`, `pdfx`, the sRGB profile, and
RGB figures (run_experiment.py flattens them — PDF/A-1 forbids transparency):
```bash
pdflatex main && bibtex main && pdflatex main && pdflatex main
```
Result: `%PDF-1.4`, embedded fonts, no links, no bookmarks, no transparency. Bundled
`IEEEtran` is v1.7a; use the conference kit / current CTAN for camera-ready.

## 5. Files

`main.tex`, `main.pdf` (PDF/A-1b, 5 pp), `refs.bib`, `main.xmpdata`,
`carbon_aware_autoscaling.ipynb`, `simcore.py`, `run_experiment.py`, `fig1..5_*.png`,
`results_mean.csv`, `summary.json`, `RESPONSE_TO_REVIEWERS.md`, `EDAS_SUBMISSION.md`,
`IEEEtran.cls/.bst`, this file.

## 6. Reference verification

All `[VERIFY]` tags resolved (Dec 2026), including a venue correction: Sukprasert et
al. = **EuroSys '24** (DOI 10.1145/3627703.3650079), not SIGMETRICS. Gandhi et al. =
TOCS 30(4):14:1–14:26; Luo et al. = SoCC '21 pp. 412–426; Radovanović et al. = IEEE
Trans. Power Systems 2023 (DOI 10.1109/TPWRS.2022.3173250). DOIs included throughout.

## 7. Honest-claims summary

- Results are a **simulation on a seeded, calibrated signal** — reported as
  illustrative magnitudes with 95% CIs, with real-data loaders provided; raw-trace
  validation remains the primary limitation.
- Models (M/G/1 exponential-tail latency, parametric power) are abstractions applied
  identically to all policies; robustness to `α`, `C_s`, `L_b` is shown.
- The carbon win is single-digit **versus an already-SLO-safe predictive baseline**;
  the large (36%) saving is over static over-provisioning. The method does **not**
  beat reactive HPA on absolute carbon — reactive is cheaper only because it
  under-provisions and violates the SLO more. Utilization tightening was found
  SLO-unsafe under bursts and is reported as a negative result.
