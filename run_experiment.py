"""
run_experiment.py (v2) -- multi-seed evaluation, sensitivity, robustness, figures.
Run: python3 run_experiment.py
Outputs: out/results_mean.csv, out/summary.json, out/fig1..5_*.png
All paper numbers come from here.
"""
from __future__ import annotations
import json, time, gc, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import simcore as sc

t0 = time.time()
os.makedirs("out", exist_ok=True)
NSEED = 20
SENS_SEED = 12
ORDER = ["Static (peak)", "Reactive HPA", "Predictive", "Proposed (full)"]
cfg = sc.Config()

def ci95(x):
    x = np.asarray(x, float)
    return 1.96 * x.std(ddof=1) / np.sqrt(len(x))

# ---------- main multi-seed ----------
per = {p: {k: [] for k in ["p50_ms","p95_ms","p99_ms","slo_viol_pct","kwh","kgco2e","mean_replicas","ci_weighted"]} for p in ORDER}
for s in range(NSEED):
    for r in sc.run_once(cfg, sc.SEED + s):
        for k in per[r["policy"]]:
            per[r["policy"]][k].append(r[k])
for p in per:
    for k in per[p]:
        per[p][k] = np.array(per[p][k], float)

rows = []
for p in ORDER:
    rows.append({"policy": p,
        **{k: per[p][k].mean() for k in per[p]},
        "slo_ci": ci95(per[p]["slo_viol_pct"]), "kg_ci": ci95(per[p]["kgco2e"]),
        "p95_ci": ci95(per[p]["p95_ms"])})
res = pd.DataFrame(rows)
res.to_csv("out/results_mean.csv", index=False)

def paired_pct(ref):  # % carbon reduction of full vs ref, per-seed paired
    d = (per[ref]["kgco2e"] - per["Proposed (full)"]["kgco2e"]) / per[ref]["kgco2e"] * 100
    return d.mean(), ci95(d)
def paired_pp(ref):   # SLO-violation reduction (pp), full vs ref
    d = per[ref]["slo_viol_pct"] - per["Proposed (full)"]["slo_viol_pct"]
    return d.mean(), ci95(d)
ciw_d = (per["Predictive"]["ci_weighted"] - per["Proposed (full)"]["ci_weighted"]) / per["Predictive"]["ci_weighted"] * 100

summary = {
    "config": {k: getattr(cfg, k) for k in ["dt_min","days","mu","slo_p95_s","p_idle_w","p_max_w",
               "power_alpha","svc_cov","u_target","defer_frac","shift_window","boot_delay","stab_down",
               "ci_mape","n_steps"]},
    "rho_star": cfg.rho_star(), "nseed": NSEED,
    "table": {p: {k: float(per[p][k].mean()) for k in per[p]} for p in ORDER},
    "table_ci": {p: {"slo": float(ci95(per[p]["slo_viol_pct"])), "kg": float(ci95(per[p]["kgco2e"])),
                     "p95": float(ci95(per[p]["p95_ms"]))} for p in ORDER},
    "carbon_vs_predictive_pct": paired_pct("Predictive"),
    "carbon_vs_reactive_pct": paired_pct("Reactive HPA"),
    "carbon_vs_static_pct": paired_pct("Static (peak)"),
    "ciw_vs_predictive_pct": (float(ciw_d.mean()), float(ci95(ciw_d))),
    "slo_red_vs_reactive_pp": paired_pp("Reactive HPA"),
    "slo_red_vs_predictive_pp": paired_pp("Predictive"),
}

# ---------- CI-forecast-error sensitivity ----------
mapes = [0.0, 0.05, 0.10, 0.20, 0.30]
sens = {"mape": mapes, "carbon_save_vs_pred": [], "carbon_save_ci": [], "slo": [], "slo_ci": []}
for mp in mapes:
    c2 = sc.Config(ci_mape=float(mp))
    saves, slos = [], []
    for s in range(SENS_SEED):
        rr = {r["policy"]: r for r in sc.run_once(c2, sc.SEED + s)}
        saves.append((rr["Predictive"]["kgco2e"] - rr["Proposed (full)"]["kgco2e"]) / rr["Predictive"]["kgco2e"] * 100)
        slos.append(rr["Proposed (full)"]["slo_viol_pct"])
    sens["carbon_save_vs_pred"].append(float(np.mean(saves)))
    sens["carbon_save_ci"].append(float(ci95(saves)))
    sens["slo"].append(float(np.mean(slos)))
    sens["slo_ci"].append(float(ci95(slos)))
summary["ci_forecast_sensitivity"] = sens

# ---------- robustness (nonlinear power, service variability, boot delay) ----------
def full_vs_pred(c2, nseed=10):
    d = []
    for s in range(nseed):
        rr = {r["policy"]: r for r in sc.run_once(c2, sc.SEED + s)}
        d.append((rr["Predictive"]["kgco2e"] - rr["Proposed (full)"]["kgco2e"]) / rr["Predictive"]["kgco2e"] * 100)
    return float(np.mean(d)), float(ci95(d))
summary["robustness"] = {
    "alpha_1.4": full_vs_pred(sc.Config(power_alpha=1.4)),
    "cov_1.5": full_vs_pred(sc.Config(svc_cov=1.5)),
    "boot_delay_4": full_vs_pred(sc.Config(boot_delay=4)),
    "rho_star_cov1.5": sc.Config(svc_cov=1.5).rho_star(),
}
# CI-forecast-error structure (Q2): iid vs autocorrelated vs biased/regime
summary["ci_error_modes"] = {
    "iid": full_vs_pred(sc.Config(ci_error_mode="iid")),
    "ar1": full_vs_pred(sc.Config(ci_error_mode="ar1")),
    "phase": full_vs_pred(sc.Config(ci_error_mode="phase")),
}

# ---------- Pareto (defer fraction sweep, multi-seed) ----------
pareto = []
for dfrac in [0.0, 0.15, 0.30, 0.45, 0.60]:
    c2 = sc.Config(defer_frac=float(dfrac))
    kg, slo = [], []
    react_kg = []
    for s in range(SENS_SEED):
        rr = {r["policy"]: r for r in sc.run_once(c2, sc.SEED + s)}
        kg.append(rr["Proposed (full)"]["kgco2e"]); slo.append(rr["Proposed (full)"]["slo_viol_pct"])
        react_kg.append(rr["Predictive"]["kgco2e"])
    save = (np.array(react_kg) - np.array(kg)) / np.array(react_kg) * 100
    pareto.append({"defer": dfrac, "save_vs_pred": float(save.mean()), "slo": float(np.mean(slo)),
                   "save_ci": float(ci95(save)), "slo_ci": float(ci95(slo))})
summary["pareto_defer"] = pareto

# ======================= FIGURES =======================
plt.rcParams.update({"font.size":8,"axes.titlesize":9,"axes.labelsize":8,"xtick.labelsize":7,
                     "ytick.labelsize":7,"legend.fontsize":7,"font.family":"serif"})
# representative single-seed signals for illustrative plots
lam, ci = sc.generate_signals(cfg, sc.SEED)
ci_hat = sc.ci_forecast(ci, cfg, sc.SEED)
hours = np.arange(cfg.n_steps)*cfg.dt_min/60.0

# Fig 1: CI time series
m = hours <= 72
fig, ax = plt.subplots(figsize=(3.3,2.5), dpi=300, constrained_layout=True)
ax.plot(hours[m], ci[m], color="#1b7837", lw=1.0)
ax.axhline(np.median(ci), color="#762a83", ls="--", lw=0.8, label="median")
ax.set_xlabel("Time (h)"); ax.set_ylabel("Grid carbon intensity (gCO$_2$eq/kWh)")
ax.set_xticks(np.arange(0,73,12)); ax.legend(loc="upper right", frameon=False)
fig.savefig("out/fig1_carbon_intensity.png", bbox_inches="tight"); plt.close(fig)

# Fig 2: p95 vs load per policy
fig, ax = plt.subplots(figsize=(3.3,2.5), dpi=300, constrained_layout=True)
pol_fns = {"Static (peak)":("#762a83",sc.policy_static),"Reactive HPA":("#d73027",sc.policy_reactive),
           "Predictive":("#4575b4",sc.policy_predictive),"Proposed (full)":("#1b7837",sc.policy_full)}
bins = np.quantile(lam, np.linspace(0,1,11)); ctr = 0.5*(bins[:-1]+bins[1:])
for name,(col,fn) in pol_fns.items():
    desired, served = fn(lam, ci, ci_hat, cfg); r = sc.actuate(desired, cfg)
    p = sc.p95_series(served, r, cfg)*1e3; idx = np.digitize(served, bins[1:-1])
    y = np.array([p[idx==k].mean() if np.any(idx==k) else np.nan for k in range(10)])
    ax.plot(ctr, y, marker="o", ms=2.5, lw=1.0, color=col, label=name)
ax.axhline(cfg.slo_p95_s*1e3, color="k", ls=":", lw=1.0, label="p95 SLO")
ax.set_xlabel("Offered load (req/s)"); ax.set_ylabel("p95 latency (ms)")
ax.set_ylim(0,320); ax.legend(loc="upper left", frameon=False)
fig.savefig("out/fig2_latency_vs_load.png", bbox_inches="tight"); plt.close(fig)

# Fig 3: CI-forecast-error sensitivity
fig, ax = plt.subplots(figsize=(3.3,2.5), dpi=300, constrained_layout=True)
x = np.array(mapes)*100
ax.errorbar(x, sens["carbon_save_vs_pred"], yerr=sens["carbon_save_ci"], marker="o", ms=3,
            lw=1.0, color="#1b7837", capsize=2, label="carbon saved vs predictive")
ax.set_xlabel("CI forecast error (MAPE, %)"); ax.set_ylabel("Carbon saved vs predictive (%)", color="#1b7837")
ax.tick_params(axis="y", labelcolor="#1b7837")
ax2 = ax.twinx()
ax2.errorbar(x, sens["slo"], yerr=sens["slo_ci"], marker="s", ms=3, lw=1.0, color="#d73027", capsize=2)
ax2.set_ylabel("SLO-violation (%)", color="#d73027"); ax2.tick_params(axis="y", labelcolor="#d73027")
ax.set_xlim(-2, 32); ax.legend(loc="lower left", frameon=False)
fig.savefig("out/fig3_ci_forecast_sensitivity.png", bbox_inches="tight"); plt.close(fig)

# Fig 4: ablation (multi-seed means + CI)
abl = ["Reactive HPA","Predictive","Proposed (full)"]; lab = ["Reactive","+Predict","+Shift (full)"]
base_kg = per["Reactive HPA"]["kgco2e"].mean()
saved = [(base_kg - per[a]["kgco2e"].mean())/base_kg*100 for a in abl]
saved_ci = [ci95((per["Reactive HPA"]["kgco2e"]-per[a]["kgco2e"])/per["Reactive HPA"]["kgco2e"]*100) for a in abl]
slo = [per[a]["slo_viol_pct"].mean() for a in abl]
slo_ci = [ci95(per[a]["slo_viol_pct"]) for a in abl]
fig, ax = plt.subplots(figsize=(3.3,2.5), dpi=300, constrained_layout=True)
xx = np.arange(len(abl))
ax.bar(xx, saved, yerr=saved_ci, color="#4575b4", width=0.6, capsize=2)
ax.axhline(0, color="k", lw=0.5)
ax.set_ylabel("Carbon vs reactive (%)"); ax.set_xticks(xx); ax.set_xticklabels(lab, rotation=20, ha="right")
ax2 = ax.twinx()
ax2.errorbar(xx, slo, yerr=slo_ci, color="#d73027", marker="s", ms=3, lw=1.0, capsize=2)
ax2.set_ylabel("SLO-violation (%)", color="#d73027"); ax2.tick_params(axis="y", labelcolor="#d73027")
ax2.set_ylim(0, max(slo)*1.5)
fig.savefig("out/fig4_ablation.png", bbox_inches="tight"); plt.close(fig)

# Fig 5: Pareto carbon saved vs SLO over defer-fraction sweep
fig, ax = plt.subplots(figsize=(3.3,2.5), dpi=300, constrained_layout=True)
px = [p["slo"] for p in pareto]; py = [p["save_vs_pred"] for p in pareto]
ax.errorbar(px, py, xerr=[p["slo_ci"] for p in pareto], yerr=[p["save_ci"] for p in pareto],
            fmt="o-", ms=3, lw=1.0, color="#1b7837", capsize=2)
for p in pareto:
    # label to the LEFT of the rightmost point so phi=0.60 is not clipped
    dx = -26 if p["defer"] >= 0.55 else 4
    ax.annotate(f"$\\phi$={p['defer']:.2f}", (p["slo"], p["save_vs_pred"]),
                textcoords="offset points", xytext=(dx,4), fontsize=6)
ax.axhline(0, color="k", lw=0.5)
xmin = min(px) - 0.2; xmax = max(px) + 0.9
ax.set_xlim(xmin, xmax)
ax.set_xlabel("SLO-violation rate (%)"); ax.set_ylabel("Carbon saved vs predictive (%)")
fig.savefig("out/fig5_pareto_defer.png", bbox_inches="tight"); plt.close(fig)

# flatten figures to RGB (PDF/A-1 forbids transparency)
try:
    from PIL import Image
    for f in ["fig1_carbon_intensity","fig2_latency_vs_load","fig3_ci_forecast_sensitivity",
              "fig4_ablation","fig5_pareto_defer"]:
        im = Image.open(f"out/{f}.png")
        if im.mode in ("RGBA","LA","P"):
            im = im.convert("RGBA"); bg = Image.new("RGB", im.size, (255,255,255))
            bg.paste(im, mask=im.split()[-1]); bg.save(f"out/{f}.png","PNG")
except Exception as e:
    print("flatten skipped:", e)

summary["runtime_s"] = time.time() - t0
with open("out/summary.json","w") as f:
    json.dump(summary, f, indent=2, default=float)

print(res[["policy","p95_ms","p99_ms","slo_viol_pct","kwh","kgco2e","mean_replicas","ci_weighted"]].round(2).to_string(index=False))
print("\ncarbon vs predictive: %.2f%% ± %.2f" % summary["carbon_vs_predictive_pct"])
print("carbon vs reactive:   %.2f%% ± %.2f" % summary["carbon_vs_reactive_pct"])
print("carbon vs static:     %.2f%% ± %.2f" % summary["carbon_vs_static_pct"])
print("CI-weighted vs pred:  %.2f%% ± %.2f" % summary["ciw_vs_predictive_pct"])
print("SLO red vs reactive:  %.2f pp ± %.2f" % summary["slo_red_vs_reactive_pp"])
print("sensitivity carbon-save:", [round(v,2) for v in sens["carbon_save_vs_pred"]])
print("robustness:", {k:(round(v[0],2) if isinstance(v,tuple) else round(v,3)) for k,v in summary["robustness"].items()})
print("ci_error_modes:", {k:round(v[0],2) for k,v in summary["ci_error_modes"].items()})
print("runtime %.1fs" % summary["runtime_s"])
