"""
simcore.py -- Carbon-Aware Predictive Autoscaling simulation core (v2).

Deterministic, seeded, vectorized simulation of a latency-sensitive microservice
tier. v2 adds, in response to peer review:
  * replica spin-up (boot) delay + HPA-style scale-down stabilization (actuator);
  * horizon-aware forecasting so predictive policies pre-launch over the boot delay;
  * an M/G/1 latency generalization with a service-time coefficient of variation
    (C_s=1 recovers the M/M/1 model);
  * a non-linear power exponent alpha (alpha=1 recovers the linear model);
  * a grid carbon-intensity (CI) forecast-error model: the controller sees a noisy
    CI, while true CI is used for accounting (removes the oracle-CI assumption);
  * a multi-seed harness (see run_experiment.py) for mean +/- 95% CI.

All numbers in the manuscript are produced by running this code. No value is
hand-authored. The same logic is mirrored in the Kaggle notebook.
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from sklearn.linear_model import Ridge

SEED = 20270115

@dataclass(frozen=True)
class Config:
    dt_min: float = 5.0
    days: int = 7
    mu: float = 50.0
    slo_p95_s: float = 0.200
    p_idle_w: float = 50.0
    p_max_w: float = 150.0
    power_alpha: float = 1.0       # non-linear power exponent (1.0 = linear)
    svc_cov: float = 1.0           # service-time coeff. of variation (1.0 = M/M/1)
    u_target: float = 0.60
    u_ceiling_carbon: float = 0.68
    defer_frac: float = 0.30
    shift_window: int = 288
    reactive_target: float = 0.60
    min_replicas: int = 2
    boot_delay: int = 2            # slots for a new replica to become servable (~10 min)
    stab_down: int = 3             # scale-down stabilization window (slots, ~15 min)
    ci_mape: float = 0.10          # CI-forecast error seen by the controller (0 = oracle)
    ci_error_mode: str = "iid"     # "iid" | "ar1" (autocorrelated) | "phase" (biased/regime)
    ci_ar: float = 0.9             # AR(1) correlation for ci_error_mode="ar1"
    ci_phase: int = 18             # forecast trough mistiming (slots) for "phase" (~90 min)

    @property
    def dt_h(self): return self.dt_min / 60.0
    @property
    def n_steps(self): return int(self.days * 24 * 60 / self.dt_min)
    @property
    def svc_k(self): return (1.0 + self.svc_cov ** 2) / 2.0  # Pollaczek-Khinchine factor

    def rho_star(self):
        """SLO-safe steady-state utilization ceiling for this C_s (solve p95<=L)."""
        # p95 = ln(20)*meanT(rho) <= L ; meanT = (1/mu)[1 + (rho/(1-rho))*k]
        # => rho/(1-rho) <= (mu*L/ln20 - 1)/k
        b = (self.mu * self.slo_p95_s / np.log(20.0) - 1.0) / self.svc_k
        return b / (1.0 + b)


# ---------------------------------------------------------------------------
# Signals (seeded, calibrated). seed selects the realization for multi-seed runs.
# ---------------------------------------------------------------------------
def _time_index(cfg):
    t = np.arange(cfg.n_steps)
    hours = t * cfg.dt_min / 60.0
    return t, hours % 24.0, ((hours // 24).astype(int) % 7)

def make_load(cfg, rng):
    _, hod, dow = _time_index(cfg)
    diurnal = (0.45 + 0.40*np.exp(-0.5*((hod-18.0)/3.5)**2)
                     + 0.25*np.exp(-0.5*((hod-12.0)/4.0)**2))
    weekly = np.where(dow < 5, 1.0, 0.72)
    base = diurnal * weekly
    noise = rng.lognormal(0.0, 0.10, size=cfg.n_steps)
    bursts = np.ones(cfg.n_steps)
    for i in rng.integers(0, cfg.n_steps, size=9):
        lo, hi = max(0, i-6), min(cfg.n_steps, i+6)
        bursts[lo:hi] *= rng.uniform(1.25, 1.6)
    shape = base * noise * bursts
    return np.clip(shape/shape.max()*6000.0, 150.0, None).astype(np.float64)

def make_carbon_intensity(cfg, rng):
    _, hod, dow = _time_index(cfg)
    base = (330.0 - 140.0*np.exp(-0.5*((hod-13.0)/2.8)**2)
                  + 90.0*np.exp(-0.5*((hod-20.0)/2.5)**2)
                  + 45.0*np.exp(-0.5*((hod-7.5)/2.0)**2))
    weekly = np.where(dow < 5, 1.0, 0.94)
    ar = np.zeros(cfg.n_steps); eps = rng.normal(0, 12.0, size=cfg.n_steps)
    for k in range(1, cfg.n_steps):
        ar[k] = 0.85*ar[k-1] + eps[k]
    return np.clip(base*weekly + ar, 90.0, 520.0).astype(np.float64)

def generate_signals(cfg, seed=SEED):
    lam = make_load(cfg, np.random.default_rng(seed))
    ci = make_carbon_intensity(cfg, np.random.default_rng(seed + 10_000))
    return lam, ci

def ci_forecast(ci, cfg, seed=SEED):
    """Noisy CI the controller sees; true CI (for accounting) is unchanged. Three
    error models: 'iid' multiplicative lognormal noise at cfg.ci_mape; 'ar1' the same
    but autocorrelated (correlation cfg.ci_ar); 'phase' a biased/regime error where
    the forecast mistimes the diurnal trough by cfg.ci_phase slots (e.g., unforeseen
    afternoon cloud cover)."""
    if cfg.ci_mape <= 0 and cfg.ci_error_mode == "iid":
        return ci.copy()
    rng = np.random.default_rng(seed + 777)
    sigma = cfg.ci_mape * np.sqrt(np.pi / 2.0)
    if cfg.ci_error_mode == "ar1":
        z = np.zeros(len(ci))
        e = rng.normal(0, sigma*np.sqrt(1 - cfg.ci_ar**2), size=len(ci))
        for k in range(1, len(ci)):
            z[k] = cfg.ci_ar*z[k-1] + e[k]
        return np.clip(ci * np.exp(z - 0.5*sigma**2), 20.0, 1000.0)
    if cfg.ci_error_mode == "phase":
        shifted = np.roll(ci, cfg.ci_phase)       # forecast trough is mistimed
        noise = rng.lognormal(-0.5*sigma**2, sigma, size=len(ci))
        return np.clip(shifted * noise, 20.0, 1000.0)
    noise = rng.lognormal(-0.5*sigma**2, sigma, size=len(ci))   # iid
    return np.clip(ci * noise, 20.0, 1000.0)


# ---------------------------------------------------------------------------
# Latency (M/G/1 sojourn mean + exponential-tail quantiles; C_s=1 -> M/M/1).
# ---------------------------------------------------------------------------
LAT_CAP_S = 5.0

def rho_of(lam, r, mu): return lam / (np.maximum(r, 1) * mu)

def mean_sojourn(lam, r, cfg):
    rho = rho_of(lam, r, cfg.mu)
    stable = rho < 1.0
    with np.errstate(divide="ignore", invalid="ignore"):
        mt = (1.0/cfg.mu) * (1.0 + np.where(stable, rho/(1.0-rho), np.inf) * cfg.svc_k)
    return np.where(stable, mt, LAT_CAP_S), stable

def _rate(lam, r, cfg):
    mt, stable = mean_sojourn(lam, r, cfg)
    return np.where(stable & (mt > 0), 1.0/np.maximum(mt, 1e-9), 0.0), stable

def p95_series(lam, r, cfg):
    rate, stable = _rate(lam, r, cfg)
    with np.errstate(divide="ignore", invalid="ignore"):
        p95 = np.where(stable, np.log(20.0)/np.maximum(rate, 1e-9), LAT_CAP_S)
    return np.minimum(p95, LAT_CAP_S)

def request_weighted_percentiles(lam, r, cfg, qs=(0.50, 0.95, 0.99)):
    rate, stable = _rate(lam, r, cfg)
    w = lam / lam.sum()
    grid = np.linspace(0.0, LAT_CAP_S, 8001)
    S = np.zeros_like(grid)
    S += (w[stable][:, None] * np.exp(-np.outer(rate[stable], grid))).sum(axis=0)
    S += w[~stable].sum() * (grid < LAT_CAP_S).astype(float)
    cdf = 1.0 - S
    return {q: float(grid[min(np.searchsorted(cdf, q), len(grid)-1)]) for q in qs}

def slo_violation_fraction(lam, r, cfg):
    rate, stable = _rate(lam, r, cfg)
    frac = np.where(stable, np.exp(-rate * cfg.slo_p95_s), 1.0)
    return float(((lam/lam.sum()) * frac).sum())


# ---------------------------------------------------------------------------
# Power + carbon (non-linear exponent alpha; alpha=1 -> linear).
# ---------------------------------------------------------------------------
def power_watts(lam, r, cfg):
    rho = np.minimum(rho_of(lam, r, cfg.mu), 1.0)
    return r * (cfg.p_idle_w + (cfg.p_max_w - cfg.p_idle_w) * rho**cfg.power_alpha)

def energy_kwh(lam, r, cfg):
    return float((power_watts(lam, r, cfg)/1000.0 * cfg.dt_h).sum())

def carbon_kg(lam, r, ci, cfg):
    return float((power_watts(lam, r, cfg)/1000.0 * cfg.dt_h * ci/1000.0).sum())

def ci_weighted_intensity(lam, r, ci, cfg):
    """Mean grid CI experienced per unit energy = sum(power*CI)/sum(power).
    Lower means energy was consumed in cleaner slots (answers reviewer Q4)."""
    p = power_watts(lam, r, cfg)
    return float((p * ci).sum() / p.sum())


# ---------------------------------------------------------------------------
# Forecaster (tiny seeded Ridge), horizon-aware (H-step-ahead pre-launch).
# ---------------------------------------------------------------------------
def _features(series, cfg):
    n = len(series); _, hod, dow = _time_index(cfg)
    day = int(24*60/cfg.dt_min)
    X = np.column_stack([np.roll(series,1), np.roll(series,2), np.roll(series,day),
                         np.sin(2*np.pi*hod/24), np.cos(2*np.pi*hod/24),
                         (dow>=5).astype(float)])
    X[:day] = X[day]
    return X

def forecast_load(series, cfg, horizon=1):
    """H-step-ahead rolling forecast (Ridge). horizon=boot_delay lets predictive
    policies pre-launch capacity to cover replica spin-up time."""
    X = _features(series, cfg); n = len(series); te = int(0.40*n)
    H = max(1, horizon)
    y = np.roll(series, -H)                       # target H steps ahead
    m = Ridge(alpha=10.0, random_state=SEED).fit(X[1:te-H], y[1:te-H])
    pred = np.clip(m.predict(X), series.min()*0.5, series.max()*1.5)
    day = int(24*60/cfg.dt_min)
    pred[:day] = np.roll(series, 1)[:day]
    return pred


# ---------------------------------------------------------------------------
# Actuator: desired -> available replicas, with boot delay + scale-down
# stabilization (applied uniformly to every policy; reflects real cluster
# behaviour and strengthens the reactive baseline, per reviewer).
# ---------------------------------------------------------------------------
def actuate(desired, cfg):
    n = len(desired); avail = np.empty(n)
    cur = float(desired[0]); below = 0; pend = []
    for t in range(n):
        if pend:
            ready = [lvl for (te, lvl) in pend if te <= t]
            if ready:
                cur = max(cur, max(ready))
            pend = [(te, lvl) for (te, lvl) in pend if te > t]
        d = float(desired[t])
        if d > cur + 1e-9:
            pend.append((t + cfg.boot_delay, d)); below = 0
        elif d < cur - 1e-9:
            below += 1
            if below >= cfg.stab_down:
                cur = d; below = 0
        else:
            below = 0
        avail[t] = cur
    return np.maximum(avail, cfg.min_replicas)


# ---------------------------------------------------------------------------
# Deferrable-load shifting (uses the CI the controller SEES = ci_hat).
# ---------------------------------------------------------------------------
def shift_deferrable(lam, ci_hat, cfg):
    """Carbon-following temporal shift: within each deferral window, water-fill the
    deferrable fraction into the lowest-CI slots first (up to cap_mult x each slot's
    own baseline load), conserving total work. Because every slot is provisioned
    burst-safely at u_target, stacking onto (high-load) low-CI slots is SLO-safe.
    Uses the CI the controller SEES (ci_hat), so forecast error degrades placement."""
    n = len(lam)
    interactive = lam * (1.0 - cfg.defer_frac)
    deferrable = lam * cfg.defer_frac
    placed = np.zeros_like(deferrable)
    W = cfg.shift_window; cap_mult = 1.15
    for s in range(0, n, W):
        e = min(s+W, n); work = deferrable[s:e].sum()
        cap = cap_mult * (interactive[s:e] + deferrable[s:e])
        headroom = np.maximum(cap - interactive[s:e], 0.0)
        alloc = np.zeros(e-s); rem = work
        for j in np.argsort(ci_hat[s:e]):                 # cheapest carbon first
            if rem <= 1e-9: break
            take = min(headroom[j], rem); alloc[j] = take; rem -= take
        if rem > 1e-6: alloc += rem/(e-s)
        placed[s:e] = alloc
    return interactive + placed, interactive, placed


# ---------------------------------------------------------------------------
# Policies -> (desired_replicas, served_load). Available replicas come from the
# actuator; evaluation uses available replicas + true CI.
# ---------------------------------------------------------------------------
def _repl(d, u, cfg): return np.maximum(np.ceil(d/(cfg.mu*u)), cfg.min_replicas)

def policy_static(lam, ci, ci_hat, cfg):
    return np.full(len(lam), max(np.ceil(lam.max()/(cfg.mu*cfg.u_target)), cfg.min_replicas)), lam

def policy_reactive(lam, ci, ci_hat, cfg):
    o = np.roll(lam, 1); o[0] = lam[0]            # provisions from last observed load
    return _repl(o, cfg.reactive_target, cfg), lam

def policy_predictive(lam, ci, ci_hat, cfg):
    pred = forecast_load(lam, cfg, horizon=cfg.boot_delay)
    return _repl(pred*1.05, cfg.u_target, cfg), lam

def policy_full(lam, ci, ci_hat, cfg):
    """Predictive pre-launch provisioning + carbon-following temporal shift, all at
    the burst-safe target utilization. Deferrable placement is known, so it is
    pre-launched over the boot delay alongside the interactive forecast."""
    H = cfg.boot_delay
    served, interactive, placed = shift_deferrable(lam, ci_hat, cfg)
    pred_int = forecast_load(interactive, cfg, horizon=H)
    return _repl(pred_int*1.05 + np.roll(placed, -H), cfg.u_target, cfg), served

POLICIES = [("Static (peak)", policy_static), ("Reactive HPA", policy_reactive),
            ("Predictive", policy_predictive), ("Proposed (full)", policy_full)]

def evaluate_policy(name, fn, lam, ci, ci_hat, cfg):
    desired, served = fn(lam, ci, ci_hat, cfg)
    r = actuate(desired, cfg)
    p = request_weighted_percentiles(served, r, cfg)
    return {"policy": name, "p50_ms": p[0.50]*1e3, "p95_ms": p[0.95]*1e3,
            "p99_ms": p[0.99]*1e3, "slo_viol_pct": slo_violation_fraction(served, r, cfg)*100,
            "kwh": energy_kwh(served, r, cfg), "kgco2e": carbon_kg(served, r, ci, cfg),
            "mean_replicas": float(np.mean(r)),
            "ci_weighted": ci_weighted_intensity(served, r, ci, cfg)}

def run_once(cfg, seed):
    lam, ci = generate_signals(cfg, seed)
    ci_hat = ci_forecast(ci, cfg, seed)
    return [evaluate_policy(n, fn, lam, ci, ci_hat, cfg) for n, fn in POLICIES]
