# EDAS Submission Metadata — IEEE SusTech 2026

Submission portal: https://edas.info/N35933 (SusTech 2026). Upload the PDF in
**PDF/A** format — `main.pdf` is already **PDF/A-1b** (ISO 19005-1), fonts embedded,
no bookmarks, no hyperlinks, no copyright footer on page 1, US-Letter, two-column,
10 pt. It is **5 pages**, within the 4–8 page limit.

> **Author order:** the author list and order in the PDF **must match** the EDAS
> registration exactly (EDAS rule; author list is locked after review). Complete the
> placeholder author block in `main.tex` before generating the final PDF, and add all
> authors in EDAS in the same order.

## Title (paste into EDAS; no symbols/math — compliant)
Carbon-Aware Predictive Autoscaling for Large-Scale Microservices: Jointly
Optimizing Latency SLOs and Operational Carbon

## Summary / Abstract (~100 words, plain text for the EDAS field)
Horizontal autoscalers right-size elastic capacity to meet latency service-level
objectives but ignore when that capacity is carbon-expensive: grid carbon intensity
can swing threefold within a day. We present a carbon-aware predictive autoscaler
that forecasts load, pre-launches replicas over the container boot delay to hold a
hard p95 SLO, and shifts a deferrable load fraction into low-carbon slots using only
a noisy carbon-intensity forecast. We formulate autoscaling as a joint latency-carbon
optimization. A seeded, reproducible simulation with replica spin-up delay, HPA
stabilization and realistic forecast error, averaged over 20 seeds, shows the policy
cuts operational carbon by 3.5% versus an SLO-matched predictive baseline at equal
capacity by running the same energy in cleaner slots, reduces SLO violations by 26%
versus reactive HPA, and cuts carbon by 36% versus static provisioning.

## Keywords (semicolon-separated for EDAS)
carbon-aware computing; predictive autoscaling; latency SLO; microservices; grid
carbon intensity; green computing; sustainable data centers

## Suggested topic / track
Green Computing and Climate-aware ICT Infrastructure.

## IEEE original-research structure (premise / process / outcome / conclusion)
The paper satisfies the required structure:
- **Premise (hypothesis):** Sections I + III — autoscalers can cut operational carbon
  under a hard p95 SLO by making scaling carbon-aware; formalized as the joint
  latency–carbon objective J, (1)–(5).
- **Process (experiments):** Sections IV + V — predictive provisioning, carbon-aware
  utilization, and deferrable-load shifting; seeded 7-day simulation on open data.
- **Outcome (results):** Section VI + Tables I–II + Figs. 1–5 — 3.5% carbon saving
  over the SLO-matched predictive baseline (20-seed, 95% CI), 36% over static,
  26% fewer SLO violations than reactive, plus CI-forecast sensitivity and robustness.
- **Conclusion:** Sections VII–VIII — lessons (prediction's carbon cost; savings
  bounded by grid variability and deferrable fraction) and future work.

## Pre-submission checklist
- [ ] Fill author block in `main.tex`; regenerate `main.pdf`; match EDAS author order.
- [x] `[VERIFY]` reference fields resolved (incl. Sukprasert → EuroSys '24).
- [ ] Re-confirm PDF/A on the final PDF (the venue also accepts the
      https://www.pdfforge.org/online/en/pdf-to-pdfa converter if EDAS flags it).
- [ ] For camera-ready, switch the bundled `IEEEtran` (v1.7a) to the conference kit /
      current CTAN version.
