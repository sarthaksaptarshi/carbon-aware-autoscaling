"""Builds carbon_aware_autoscaling.ipynb (Kaggle-ready, v2, numbered steps).
Embeds the exact simcore v2 model so the notebook reproduces the paper."""
import nbformat as nbf
from nbformat.v4 import new_notebook, new_markdown_cell, new_code_cell

SIMCORE = open("simcore.py").read().replace("from __future__ import annotations\n", "")

nb = new_notebook(); cells = []
def md(s): cells.append(new_markdown_cell(s))
def code(s): cells.append(new_code_cell(s))

md(r"""# Carbon-Aware Predictive Autoscaling for Large-Scale Microservices
**Reproducible companion notebook (v2)** for the IEEE SusTech paper. Revised to add,
per peer review: replica **boot delay** + **HPA stabilization**, an **M/G/1** latency
generalization, a **non-linear power** option, a **CI-forecast-error** model (no oracle
CI), and a **multi-seed** evaluation with 95% confidence intervals.

Seeded, deterministic, CPU-only; runs end-to-end on the Kaggle free tier in ~2 min and
reproduces every number/figure in the manuscript.

**Data provenance.** Real open datasets are auto-detected under `/kaggle/input`
(Step 0); otherwise a seeded signal calibrated to their published statistics is used.
Multi-seed results use the seeded signal (many realizations); a single real-data run is
also reported when datasets are attached.

Steps: **0** data+licenses · **1** load/clean/align · **2** calibrate power · **3**
model + policies · **4** multi-seed simulate · **5** figures · **6** export.""")

md(r"""## Step 0 — Dataset selection & license check
| Role | Open source | License | Attach on Kaggle |
|---|---|---|---|
| Grid carbon intensity | UK National Grid ESO / `carbonintensity.org.uk` | **NESO Open Data Licence** | *Add Data* → "carbon intensity"; confirm Open/CC badge |
| Grid CI (substitute) | Electricity Maps Data Portal | **ODbL** | upload CSV |
| Workload trace | Alibaba Cluster Trace 2018 `machine_usage.cpu_util_percent` | open (academic) | upload / re-hosted copy |
| Workload (substitute) | Google cluster-data 2019 | **CC-BY** | re-hosted copy |

Confirm the license badge on each dataset page before use; reject non-commercial/unclear.
Kaggle re-hosts change slugs, so the loader scans `/kaggle/input` by filename/column.""")

code(r"""# --- environment, seeds, timing, resource hygiene ---
import os, gc, json, time, resource, warnings
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge
from dataclasses import dataclass
warnings.filterwarnings("ignore")
OUT = "/kaggle/working" if os.path.isdir("/kaggle/working") else "./out"
INP = "/kaggle/input" if os.path.isdir("/kaggle/input") else "./_noinput"
os.makedirs(OUT, exist_ok=True)
_t={}; _dur={}
def tic(s): _t[s]=time.time()
def toc(s):
    _dur[s]=time.time()-_t[s]; print(f"[wall-clock] {s}: {_dur[s]:.1f}s"); return _dur[s]
def peak_ram_mb(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.0
print("numpy",np.__version__,"| pandas",pd.__version__,"| OUT",OUT)""")

md(r"""## Steps 2–3 — Simulation model and policies
The cell below is the exact `simcore` module used to produce the paper: M/G/1 latency
with SLO-safe ceiling, non-linear power, operational-carbon accounting, boot-delay +
stabilization actuator, horizon-aware forecaster, carbon-following temporal shift, and
the four policies (static, reactive HPA, predictive, proposed).""")
code(SIMCORE)

md(r"""## Step 1 — Load real data if attached, else seeded calibrated signal
Efficient I/O: read only needed columns, downcast to float32 for storage, resample to
the fixed horizon; the simulation math runs in float64 for reproducibility.""")
code(r'''def _find(keys):
    if not os.path.isdir(INP): return None
    for root,_,fs in os.walk(INP):
        for f in fs:
            if f.lower().endswith((".csv",".parquet")) and any(k in f.lower() for k in keys):
                return os.path.join(root,f)
    return None
def _resample(v,n):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    return None if len(v)==0 else np.interp(np.linspace(0,1,n),np.linspace(0,1,len(v)),v)

def real_or_seeded(cfg):
    """Return (lam, ci, source). Uses attached data when present, else seeded."""
    lam, ci = generate_signals(cfg, SEED)   # seeded default
    src = "seeded-calibrated"
    pc = _find(["carbon","intensity","co2","emission"])
    pw = _find(["machine_usage","cpu","workload","trace","usage","instance"])
    if pc:
        try:
            d=pd.read_csv(pc); col=next((c for c in d.columns if any(k in c.lower() for k in
                ["intensity","gco2","carbon","actual","direct"]) and pd.api.types.is_numeric_dtype(d[c])),None)
            if col is not None:
                v=_resample(d[col].astype("float32").values,cfg.n_steps)
                if v is not None: ci=np.clip(v,20,1000).astype(float); src="real-data"
        except Exception as e: print("carbon load failed:",e)
    if pw:
        try:
            d=pd.read_csv(pw); col=next((c for c in d.columns if any(k in c.lower() for k in
                ["cpu_util","avg_cpu","cpu","util"]) and pd.api.types.is_numeric_dtype(d[c])),None)
            if col is not None:
                v=_resample(d[col].astype("float32").values,cfg.n_steps)
                if v is not None:
                    v=v-np.nanmin(v); v=v/(np.nanmax(v)+1e-9)
                    lam=np.clip(v*6000.0,150.0,None).astype(float); src="real-data"
        except Exception as e: print("workload load failed:",e)
    return lam, ci, src

cfg = Config()
tic("step1")
lam, ci, src = real_or_seeded(cfg)
print(f"source={src} | rho*={cfg.rho_star():.3f} | load mean {lam.mean():.0f} peak {lam.max():.0f} | "
      f"CI mean {ci.mean():.0f} range {ci.min():.0f}-{ci.max():.0f}")
df_in = pd.DataFrame({"lambda_rps":lam.astype("float32"),"ci":ci.astype("float32")})
try: df_in.to_parquet(f"{OUT}/aligned_inputs.parquet")
except Exception: df_in.to_csv(f"{OUT}/aligned_inputs.csv",index=False)
del df_in; gc.collect(); toc("step1"); print(f"peak RAM {peak_ram_mb():.0f} MB")''')

md(r"""## Step 4 — Multi-seed simulation (mean ± 95% CI)""")
code(r'''tic("step4")
NSEED=20; ORDER=["Static (peak)","Reactive HPA","Predictive","Proposed (full)"]
per={p:{k:[] for k in ["p50_ms","p95_ms","p99_ms","slo_viol_pct","kwh","kgco2e","mean_replicas","ci_weighted"]} for p in ORDER}
for s in range(NSEED):
    for r in run_once(cfg, SEED+s):
        for k in per[r["policy"]]: per[r["policy"]][k].append(r[k])
for p in per:
    for k in per[p]: per[p][k]=np.array(per[p][k],float)
def ci95(x): x=np.asarray(x,float); return 1.96*x.std(ddof=1)/np.sqrt(len(x))
tbl=pd.DataFrame([{"policy":p,"p95_ms":per[p]["p95_ms"].mean(),"p99_ms":per[p]["p99_ms"].mean(),
    "slo_%":per[p]["slo_viol_pct"].mean(),"slo_CI":ci95(per[p]["slo_viol_pct"]),
    "kWh":per[p]["kwh"].mean(),"kgCO2e":per[p]["kgco2e"].mean(),"kg_CI":ci95(per[p]["kgco2e"]),
    "replicas":per[p]["mean_replicas"].mean(),"CIw":per[p]["ci_weighted"].mean()} for p in ORDER])
print(tbl.round(2).to_string(index=False))
dP=(per["Predictive"]["kgco2e"]-per["Proposed (full)"]["kgco2e"])/per["Predictive"]["kgco2e"]*100
dS=(per["Static (peak)"]["kgco2e"]-per["Proposed (full)"]["kgco2e"])/per["Static (peak)"]["kgco2e"]*100
dsl=per["Reactive HPA"]["slo_viol_pct"]-per["Proposed (full)"]["slo_viol_pct"]
print(f"\ncarbon vs predictive: {dP.mean():.2f}% ± {ci95(dP):.2f} (paired)")
print(f"carbon vs static:     {dS.mean():.2f}% ± {ci95(dS):.2f}")
print(f"SLO reduction vs reactive: {dsl.mean():.2f} pp ± {ci95(dsl):.2f}")
toc("step4"); print(f"peak RAM {peak_ram_mb():.0f} MB")''')

md(r"""## Step 5 — Figures (300 dpi, single-column): CI, latency, ablation, CI-forecast sensitivity, Pareto""")
code(r'''tic("step5")
plt.rcParams.update({"font.size":8,"axes.labelsize":8,"xtick.labelsize":7,"ytick.labelsize":7,
                     "legend.fontsize":7,"font.family":"serif"})
hours=np.arange(cfg.n_steps)*cfg.dt_min/60.0; ci_hat=ci_forecast(ci,cfg,SEED)
# Fig1 CI
m=hours<=72; fig,ax=plt.subplots(figsize=(3.3,2.5),dpi=300,constrained_layout=True)
ax.plot(hours[m],ci[m],color="#1b7837",lw=1.0); ax.axhline(np.median(ci),color="#762a83",ls="--",lw=0.8,label="median")
ax.set_xlabel("Time (h)"); ax.set_ylabel("Grid carbon intensity (gCO$_2$eq/kWh)"); ax.legend(frameon=False)
fig.savefig(f"{OUT}/fig1_carbon_intensity.png",bbox_inches="tight"); plt.close(fig)
# Fig2 latency vs load
fig,ax=plt.subplots(figsize=(3.3,2.5),dpi=300,constrained_layout=True)
for name,(col,fn) in {"Static (peak)":("#762a83",policy_static),"Reactive HPA":("#d73027",policy_reactive),
        "Predictive":("#4575b4",policy_predictive),"Proposed (full)":("#1b7837",policy_full)}.items():
    des,srv=fn(lam,ci,ci_hat,cfg); r=actuate(des,cfg); p=p95_series(srv,r,cfg)*1e3
    bins=np.quantile(lam,np.linspace(0,1,11)); idx=np.digitize(srv,bins[1:-1])
    y=[p[idx==k].mean() if np.any(idx==k) else np.nan for k in range(10)]
    ax.plot(0.5*(bins[:-1]+bins[1:]),y,marker="o",ms=2.5,lw=1.0,color=col,label=name)
ax.axhline(cfg.slo_p95_s*1e3,color="k",ls=":",lw=1.0,label="p95 SLO"); ax.set_ylim(0,320)
ax.set_xlabel("Offered load (req/s)"); ax.set_ylabel("p95 latency (ms)"); ax.legend(loc="upper left",frameon=False)
fig.savefig(f"{OUT}/fig2_latency_vs_load.png",bbox_inches="tight"); plt.close(fig)
# Fig4 ablation
abl=["Reactive HPA","Predictive","Proposed (full)"]; lab=["Reactive","+Predict","+Shift (full)"]
base=per["Reactive HPA"]["kgco2e"].mean()
sv=[(base-per[a]["kgco2e"].mean())/base*100 for a in abl]
svc=[ci95((per["Reactive HPA"]["kgco2e"]-per[a]["kgco2e"])/per["Reactive HPA"]["kgco2e"]*100) for a in abl]
sl=[per[a]["slo_viol_pct"].mean() for a in abl]; slc=[ci95(per[a]["slo_viol_pct"]) for a in abl]
fig,ax=plt.subplots(figsize=(3.3,2.5),dpi=300,constrained_layout=True); xx=np.arange(3)
ax.bar(xx,sv,yerr=svc,color="#4575b4",width=0.6,capsize=2); ax.axhline(0,color="k",lw=0.5)
ax.set_ylabel("Carbon vs reactive (%)"); ax.set_xticks(xx); ax.set_xticklabels(lab,rotation=20,ha="right")
ax2=ax.twinx(); ax2.errorbar(xx,sl,yerr=slc,color="#d73027",marker="s",ms=3,lw=1.0,capsize=2)
ax2.set_ylabel("SLO-violation (%)",color="#d73027"); ax2.tick_params(axis="y",labelcolor="#d73027"); ax2.set_ylim(0,max(sl)*1.5)
fig.savefig(f"{OUT}/fig4_ablation.png",bbox_inches="tight"); plt.close(fig)
# Fig3 CI-forecast sensitivity
mapes=[0.0,0.05,0.10,0.20,0.30]; SS=8; save=[]; savc=[]; slo=[]; sloc=[]
for mp in mapes:
    c2=Config(ci_mape=float(mp)); a=[]; b=[]
    for s in range(SS):
        rr={r["policy"]:r for r in run_once(c2,SEED+s)}
        a.append((rr["Predictive"]["kgco2e"]-rr["Proposed (full)"]["kgco2e"])/rr["Predictive"]["kgco2e"]*100)
        b.append(rr["Proposed (full)"]["slo_viol_pct"])
    save.append(np.mean(a)); savc.append(ci95(a)); slo.append(np.mean(b)); sloc.append(ci95(b))
fig,ax=plt.subplots(figsize=(3.3,2.5),dpi=300,constrained_layout=True); x=np.array(mapes)*100
ax.errorbar(x,save,yerr=savc,marker="o",ms=3,lw=1.0,color="#1b7837",capsize=2,label="carbon saved vs predictive")
ax.set_xlabel("CI forecast error (MAPE, %)"); ax.set_ylabel("Carbon saved vs predictive (%)",color="#1b7837")
ax.tick_params(axis="y",labelcolor="#1b7837")
ax2=ax.twinx(); ax2.errorbar(x,slo,yerr=sloc,marker="s",ms=3,lw=1.0,color="#d73027",capsize=2)
ax2.set_ylabel("SLO-violation (%)",color="#d73027"); ax2.tick_params(axis="y",labelcolor="#d73027")
ax.legend(loc="lower left",frameon=False)
fig.savefig(f"{OUT}/fig3_ci_forecast_sensitivity.png",bbox_inches="tight"); plt.close(fig)
# Fig5 Pareto defer
pk=[]
for dfrac in [0.0,0.15,0.30,0.45,0.60]:
    c2=Config(defer_frac=float(dfrac)); kg=[]; sl2=[]; pr=[]
    for s in range(SS):
        rr={r["policy"]:r for r in run_once(c2,SEED+s)}
        kg.append(rr["Proposed (full)"]["kgco2e"]); sl2.append(rr["Proposed (full)"]["slo_viol_pct"]); pr.append(rr["Predictive"]["kgco2e"])
    sv2=(np.array(pr)-np.array(kg))/np.array(pr)*100
    pk.append((dfrac,sv2.mean(),np.mean(sl2),ci95(sv2),ci95(sl2)))
fig,ax=plt.subplots(figsize=(3.3,2.5),dpi=300,constrained_layout=True)
ax.errorbar([p[2] for p in pk],[p[1] for p in pk],xerr=[p[4] for p in pk],yerr=[p[3] for p in pk],
            fmt="o-",ms=3,lw=1.0,color="#1b7837",capsize=2)
for p in pk: ax.annotate(f"$\\phi$={p[0]:.2f}",(p[2],p[1]),textcoords="offset points",xytext=(4,3),fontsize=6)
ax.axhline(0,color="k",lw=0.5); ax.set_xlabel("SLO-violation rate (%)"); ax.set_ylabel("Carbon saved vs predictive (%)")
fig.savefig(f"{OUT}/fig5_pareto_defer.png",bbox_inches="tight"); plt.close(fig)
print("figures ->",OUT); toc("step5")''')

md(r"""## Step 6 — Export results + checklist""")
code(r'''tic("step6")
tbl.to_csv(f"{OUT}/results_mean.csv",index=False)
summ={"seed":SEED,"nseed":NSEED,"source":src,"rho_star":cfg.rho_star(),
      "config":{k:getattr(cfg,k) for k in ["mu","slo_p95_s","boot_delay","stab_down","ci_mape","defer_frac","power_alpha","svc_cov"]},
      "carbon_vs_predictive_pct":[float(dP.mean()),float(ci95(dP))],
      "carbon_vs_static_pct":[float(dS.mean()),float(ci95(dS))],
      "table":{p:{k:float(per[p][k].mean()) for k in per[p]} for p in ORDER}}
json.dump(summ,open(f"{OUT}/summary.json","w"),indent=2,default=float)
for f in ["fig1_carbon_intensity","fig2_latency_vs_load","fig3_ci_forecast_sensitivity","fig4_ablation","fig5_pareto_defer"]:
    assert os.path.exists(f"{OUT}/{f}.png")
print("exported:",sorted(os.listdir(OUT))); toc("step6")
print(f"\nTOTAL {sum(_dur.values()):.0f}s | peak RAM {peak_ram_mb():.0f} MB")''')

md(r"""## Reproducibility checklist
- **Seed** 20270115; multi-seed = 20 seeds; deterministic.
- **Datasets**: NESO/`carbonintensity.org.uk` (Open) or Electricity Maps (ODbL);
  Alibaba-2018 `machine_usage` (open) or Google 2019 (CC-BY); else seeded-calibrated.
  Confirm each license badge before use.
- **Model**: M/G/1 latency ($C_s{=}1$ default), non-linear power ($\alpha{=}1$),
  boot delay 2 slots, scale-down stabilization 3 slots, CI-forecast MAPE 10%.
- **Runtime** CPU-only, < 2 min; **peak RAM** printed above (well under 13 GB).
- **Outputs** in `/kaggle/working`: `results_mean.csv`, `summary.json`, 5 × 300-dpi figures.
- Headline numbers come from the seeded signal and are labelled as such in the paper;
  attach the real open traces for camera-ready regeneration.""")

nb["cells"]=cells
nb["metadata"]={"language_info":{"name":"python"},"kernelspec":{"name":"python3","display_name":"Python 3"}}
nbf.write(nb, open("carbon_aware_autoscaling.ipynb","w"))
print("wrote notebook with",len(cells),"cells")
