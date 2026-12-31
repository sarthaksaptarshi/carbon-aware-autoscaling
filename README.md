# Carbon-Aware Predictive Autoscaling for Large-Scale Microservices

Reproducibility package for the IEEE SusTech paper **"Carbon-Aware Predictive
Autoscaling for Large-Scale Microservices: Jointly Optimizing Latency SLOs and
Operational Carbon."**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
<!-- After minting a Zenodo DOI (see docs/PUBLISHING.md), add:
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) -->

**Authors:** Dilip Srinivas Krovi, Sarthak Saptarshi Bandopadhyay, Srikanth Uppala,
Akhilesh Rai (Citibank).

---

## What this is

A latency-sensitive microservice tier is autoscaled to hold a hard p95 latency SLO
while cutting operational carbon. The controller (i) forecasts load and **pre-launches**
replicas over the container boot delay, and (ii) shifts a deferrable load fraction into
low-carbon-intensity (CI) time slots using only a **noisy** CI forecast. Everything is a
seeded, deterministic, CPU-only simulation that reproduces every number and figure in
the paper.

### Headline results (20-seed mean, 95% CI)

| Comparison | Result |
|---|---|
| Carbon vs. SLO-matched predictive baseline (equal capacity) | **−3.5% ± 0.1%** |
| CI-weighted intensity of consumed energy (vs. predictive) | −2.9% ± 0.1% |
| SLO violations vs. reactive HPA | −26% |
| Carbon vs. static peak provisioning | −35.9% ± 3.0% |
| Robustness: CI-forecast MAPE 0 → 30% | 4.9% → 1.8% saving |
| Robustness: AR(1) correlated / 90-min biased CI error | 4.4% / 2.9% |
| Negative result | utilization *tightening* is SLO-unsafe under ~1.6× bursts |

## Repository layout

```
.
├── simcore.py                     # simulation core: M/G/1 latency, power, carbon,
│                                  #   boot-delay actuator, forecaster, policies
├── run_experiment.py              # multi-seed campaign -> results + 5 figures
├── build_notebook.py              # regenerates the Kaggle notebook from simcore.py
├── carbon_aware_autoscaling.ipynb # Kaggle-ready notebook (steps 0-6)
├── paper/                         # IEEEtran LaTeX source + compiled PDF/A + figures
├── results/                       # results_mean.csv, summary.json (canonical outputs)
├── docs/                          # reproducibility, response-to-reviewers, EDAS,
│                                  #   camera-ready notes, and PUBLISHING.md
├── requirements.txt
├── CITATION.cff                   # citation metadata (GitHub "Cite this repository")
├── .zenodo.json                   # archival metadata for Zenodo
└── LICENSE                        # MIT (code)
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt

# reproduce the paper's tables and figures (writes ./out/, ~1-2 min, CPU only)
python run_experiment.py

# (optional) regenerate the Kaggle notebook from the model source
python build_notebook.py
```

`run_experiment.py` prints the main table plus the paired carbon/SLO comparisons, the
CI-forecast sensitivity, the robustness sweeps, and the CI-error-structure results, and
writes `out/results_mean.csv`, `out/summary.json`, and `out/fig1..5_*.png`. The
committed copies under `results/` and `paper/figures/` were produced by the same script.

### Run on Kaggle (optional, with real open data)

Open `carbon_aware_autoscaling.ipynb` on Kaggle (CPU session, Run All). It auto-detects
real open datasets under `/kaggle/input` — UK National Grid ESO / `carbonintensity.org.uk`
(NESO Open Data Licence) and Alibaba Cluster Trace 2018 `machine_usage` (open), with
Electricity Maps (ODbL) and Google cluster-data 2019 (CC-BY) as substitutes — and
otherwise regenerates the seeded calibrated signal. See `docs/REPRODUCIBILITY.md`.

### Build the paper (PDF/A-1b)

```bash
cd paper
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## Reproducibility

Deterministic and seeded (global seed `20270115`; 20 seeds for the campaign). CPU-only,
no GPU, under two minutes, peak RAM < 0.5 GB. Full checklist in
`docs/REPRODUCIBILITY.md`. Headline numbers come from the seeded calibrated signal and
are reported as illustrative magnitudes with confidence intervals; the real-data path is
provided for regeneration.

## How to cite

Please cite the paper (see `CITATION.cff`). Once the Zenodo DOI is minted
(`docs/PUBLISHING.md`), cite the software archive by its DOI as well.

## License

Code is MIT-licensed (`LICENSE`). The manuscript text/figures are © the authors / IEEE
under the applicable copyright transfer — confirm redistribution terms before posting
the final *published* PDF (the pre-print/accepted version is generally allowed; check the
IEEE policy). If this repository is published under an organization account, confirm the
license choice with your employer.
