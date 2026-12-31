# Response to Reviewers

**Manuscript:** Carbon-Aware Predictive Autoscaling for Large-Scale Microservices:
Jointly Optimizing Latency SLOs and Operational Carbon
**Decision:** Weak Reject (2/5) — major revision

We thank the reviewer for the careful, constructive, high-confidence review. We have
substantially revised the paper and the accompanying code. The most consequential
changes: (i) every result is now a **20-seed mean with 95% confidence intervals**;
(ii) the controller no longer assumes an **oracle CI** — it uses a noisy CI forecast,
and we add a forecast-error **sensitivity study**; (iii) the system model now includes
**replica boot delay** and **HPA scale-down stabilization** (for *all* policies,
strengthening the reactive baseline), an **M/G/1** latency generalization, and a
**non-linear power** option, with robustness checks for each; and (iv) all editorial
issues are fixed. One finding changed the design: under bursty load, carbon-aware
utilization *tightening* is not SLO-safe, so we removed it and obtain the carbon
benefit from temporal shifting alone — reported transparently as a negative result.

Point-by-point responses follow; reviewer text is paraphrased in *italics*.

---

## Review criteria

**Technical Soundness (2/5): *optimistic models; oracle CI; no multi-seed variance.***
Addressed on all three counts. The latency model is generalized to **M/G/1** with a
service-time coefficient of variation `C_s` (Eq. 1); `C_s=1` recovers the original
M/M/1, and the SLO-safe ceiling now depends on `C_s` (0.70 at `C_s=1`, 0.59 at
`C_s=1.5`). The power model carries a **non-linear exponent** `α` (Eq. 2). The CI
signal is no longer an oracle (see Q2). Every number is now a **20-seed mean ± 95%
CI** (Table II), with paired per-seed differences for comparisons.

**Experimental Rigor (2/5): *single synthetic seed; baseline lacks
stabilization/cooldown.*** The evaluation is now **20 seeds with 95% CIs**. The
reactive baseline (and all policies) now run through an **actuator** with replica
boot delay and scale-down stabilization (Eq. 5), so the reactive baseline is no
longer a bare one-slot lag. The headline results remain simulation-based on a
calibrated signal; we are explicit that this is the **primary remaining limitation**
and have added drop-in loaders for the real open datasets (see Q1).

**Clarity & Presentation (3/5): *missing Eq (5), Table I symbols, [VERIFY] tags.***
All fixed (see Editorial, below).

**Reproducibility (4/5).** Maintained and strengthened: the notebook now runs the full
20-seed campaign plus the sensitivity and robustness studies, still CPU-only and under
two minutes, and reproduces every table and figure exactly.

## Major weaknesses

**1. Synthetic evaluation instead of raw traces.** We agree this is the most important
limitation and now state it plainly in the Abstract, Setup, and Threats. The companion
notebook auto-detects and loads the real open datasets (UK NESO / `carbonintensity.org.uk`;
Alibaba-2018 `machine_usage`; Google-2019 as a CC-BY substitute) when attached, and
otherwise regenerates the seeded calibrated signal; the two paths share identical model
code. We report the seeded numbers as **illustrative magnitudes with confidence
intervals**, not production guarantees, and position raw-trace validation across
regions and seasons as the first item of future work.

**2. Overly idealized system assumptions.** The revision adds: **replica boot delay**
`L_b` and **scale-down stabilization** `S_d` (Eq. 5, applied to every policy);
**M/G/1** service-time variability `C_s`; and a **non-linear power** exponent `α`. We
verify the main result is robust to each: the carbon saving over the predictive
baseline is 3.5% (nominal), 3.3% at `α=1.4`, 3.5% at `C_s=1.5`, and 3.2% at a doubled
boot delay `L_b=4`.

**3. Oracle carbon-intensity signal.** The controller now sees a **CI forecast with
error**, not true CI; true CI is used only for accounting. Fig. 3 sweeps CI-forecast
MAPE from 0 to 30%: the carbon saving over predictive falls from 4.9% (oracle) to 3.4%
at a realistic 10% MAPE and remains positive (1.8%) at 30% MAPE, while SLO is
essentially unaffected. The method therefore does **not** require perfect CI forecasts.

**4. Simplified reactive baseline.** The reactive baseline now includes the same boot
delay and a scale-down stabilization window (Eq. 5), i.e., it is a fairer,
Kubernetes-HPA-like controller rather than a pure one-slot lag. Its SLO-violation rate
(3.06% ± 0.09) reflects this stronger baseline.

**5. Lack of statistical significance.** All metrics are now **20-seed means with 95%
confidence intervals** (Table II), and the key comparisons are reported as **paired**
per-seed differences: carbon vs. predictive −3.5% ± 0.1, CI-weighted intensity
−2.9% ± 0.1, SLO vs. reactive −0.80 ± 0.13 pp.

## Detailed & editorial comments

**Missing Equation (5) label.** The provisioning rule is now a numbered equation, and
the replica-dynamics actuator it depends on is Eq. (5); all displayed equations (1)–(6)
are numbered.

**Inconsistent CI swing (112% vs 97%).** Reconciled. We now define the swing once as
(max − min)/mean ≈ 99% (154–463 gCO₂eq/kWh) and use that figure consistently in both
Section V and the Fig. 1 caption.

**Unresolved [VERIFY] placeholders.** All removed. In doing so we also **corrected a
venue error**: Sukprasert et al. is EuroSys '24 (not SIGMETRICS/POMACS). Remaining
entries carry verified pages/DOIs (e.g., Gandhi et al., TOCS 30(4):14:1–14:26; Luo et
al., SoCC '21, pp. 412–426). The author block remains a placeholder to be completed for
camera-ready, as required.

**Table I symbol formatting.** Table I has been re-typeset; parameter symbols render
correctly (λ_t, r_t, available replicas a_t, utilization ϱ_t, γ, φ, plus the new
`C_s`, `α`, `L_b`, `S_d`). The garbling the reviewer saw was a PDF text-extraction
artifact; the symbols are now explicit and consistent with the equations.

**Deferrable-fraction realism.** We added a discussion of which traffic is plausibly
deferrable (asynchronous writes, analytics/ETL, prefetch, co-located ML-inference
batch) versus synchronous request paths that are not, and note φ should be set per
service. Fig. 5 reports the full carbon–SLO trade-off as φ varies from 0 to 0.60.

## Questions for the authors

**Q1. Performance on raw UK NESO and Alibaba-2018 traces.** The notebook loads these
real open datasets directly when attached (drop-in loaders by filename/column), using
the same model code as the seeded path. Raw-trace validation across multiple grids and
seasons is the primary item of future work; the current paper reports calibrated-signal
results with confidence intervals and is explicit about this scope.

**Q2. Sensitivity to CI-forecast error.** Now quantified (Fig. 3). Carbon saving over
predictive: 4.9% (0% MAPE) → 3.4% (10%) → 2.4% (20%) → 1.8% (30%); SLO essentially
unchanged because placement respects per-slot capacity caps regardless of CI accuracy.

**Q3. Effect of container startup latency and stabilization windows.** Both are now
modeled (boot delay `L_b = 2` slots; stabilization `S_d = 3` slots). Predictive
policies pre-launch over the boot delay to stay SLO-safe, which is precisely why they
beat the (boot-delayed, lagging) reactive baseline. At a doubled boot delay
(`L_b = 4`), the carbon saving holds at 3.2%.

**Q4. Why lower carbon than reactive/predictive at similar mean replicas.** This is now
answered directly with a new metric. The proposed policy uses ~equal capacity to the
predictive baseline (99.0 vs. 100.4 replicas) yet lower carbon because temporal
shifting lowers the **CI-weighted intensity of consumed energy** from 311.7 to 302.8
gCO₂eq/kWh (−2.9% ± 0.1): the same energy runs in cleaner slots. We report
`CI-weighted intensity` as a column in Table II and explain the mechanism in Section VI.
(Note: the proposed policy is not cheaper in absolute carbon than *reactive* HPA —
reactive attains lower carbon only by under-provisioning, which is exactly why it
violates the SLO more often; the fair, SLO-matched comparison is against predictive.)

---

We believe these revisions address the reviewer's concerns and materially strengthen
the paper's rigor and honesty. We are grateful for the feedback.

---

# Response to Reviewers — Round 2 (camera-ready, WA 3/5)

We thank the reviewer for the upgrade to Weak Accept and for the precise,
actionable camera-ready list. All items are addressed below. We verified every
flagged rendering item by rasterizing the compiled PDF at 150 dpi.

## Genuine fixes applied
- **Fig. 5 clipped labels.** Real defect. The $\phi=0.60$ annotation overran the
  right edge; we widened the x-axis margin and moved the rightmost label inward, so
  all $\phi$ labels ($0.00$–$0.60$) are now fully visible and unclipped.
- **p99 trade-off (Q1).** We added a prose explanation: the proposed policy's p99
  ($291$\,ms) exceeds the predictive baseline's ($234$\,ms) because temporal shifting
  stacks deferrable work into low-CI slots, raising per-slot utilization there and
  lengthening the upper tail—kept within the p95 SLO by construction. Operators
  needing a tighter p99 can lower $\phi$.
- **Correlated / biased CI error (Q2).** New analysis. Beyond independent noise, we
  now test (i) autocorrelated error (AR(1), $\rho=0.9$) and (ii) a biased forecast
  that mistimes the diurnal trough by 90 min. The carbon saving holds at **4.4%**
  under AR(1) (correlated error preserves the within-window CI ranking water-filling
  relies on) and degrades gracefully to **2.9%** under the trough-mistiming bias.
  Added to Section VI and Threats to Validity.

## Items that render correctly (PDF text-extraction artifacts)
The reviewer's PDF text extractor mangles LaTeX math-font glyphs; the following all
render correctly in the compiled PDF (verified by rasterization), so no change was
needed beyond confirming them:
- **Table II "01.1$\pm$18.6".** The value is **801.1 $\pm$ 18.6** kgCO$_2$e
  (= 2554 kWh scaled by the CI-weighted intensity), exactly as the reviewer
  surmised; the leading digit is present in the PDF.
- **Table I "missing $\gamma$ / blank row".** $\gamma$ (forecast safety margin,
  $0.05$) is present; the only em-dash is the utilization row $\varrho_t$, which has
  no fixed value by definition. All symbols ($\lambda_t$, $r_t$, $a_t$, $\varrho_t$,
  $C_s$, $\alpha$, $L_b$, $S_d$, $\gamma$, $\phi$, …) render.
- **Equation (1)–(2) "corrupted symbols" and "$a_t$ shown as at".** These display
  correctly; the corruption is in the extracted text layer, not the typeset output.

## Remaining, acknowledged
- **Synthetic signal.** Still the primary limitation, stated plainly; real-data
  loaders are provided and raw-trace validation is future work.
- **Author metadata.** Remains a placeholder to be completed for the camera-ready, as
  required; the author list must match the EDAS registration order.

---

# Round 3 — Acceptance (A, 4/5)

We thank the reviewer for accepting the paper and for the camera-ready checklist. We
verified each remaining item against the compiled PDF (raster + `pdftotext -layout`):
the γ symbol in Table I (value 0.05), the Eq. (1) p95-SLO line, Fig. 5's φ labels, and
the single Table II header on Page 4 all render and extract correctly — the residual
garbling is in the reviewer tool's text extraction of LaTeX math glyphs, not in the
typeset output. The one genuine open item, author metadata, will be completed before
final submission (the author list/order will match the EDAS registration). See
`CAMERA_READY_NOTES.md` for details and the author-block template.
