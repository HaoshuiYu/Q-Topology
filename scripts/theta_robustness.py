"""Theta robustness battery (gates the horizon-exponent claim).

The 140 pooled rows are NOT iid: the 4 eps rows per (cell, gamma) share seed
curves, and the 5 gamma rows per cell share graph instances. Three checks,
all reusing fit_form / profile_theta (the registered censored-likelihood
machinery -- no new estimator):

(A) CELL-LEVEL cluster bootstrap: resample the 7 cells with replacement,
    refit free-theta F1 per replicate; percentile CI of theta-hat. The most
    conservative clustering (everything correlated within a cell moves as one).
(B) Leave-one-gamma-out: drop gamma=0.85, then gamma=0.45; re-profile theta
    on the remaining 4 gammas; does the exclusion of 4 survive?
(C) Relative-eps convention: the registered difficulty uses ABSOLUTE eps on
    ||Q - Q*||_inf while the Q*-scale grows like 1/(1-gamma) -- a potential
    confound for theta. Spot-check: hold the RELATIVE target rho = eps*(1-gamma)
    fixed, evaluate D at eps(gamma) = rho/(1-gamma) by log-log interpolation of
    each (cell, gamma)'s four measured points, refit free-theta.

Writes docs/theta_robustness.md with a survives-YES/NO verdict per check.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd
from numpy.random import SeedSequence

from qbound.analysis.fits import fit_form
from qbound.analysis.profile import CHI2_95_DF1, exclusion_statement, profile_theta
from qbound.seeds import rng_from

COLS = ("t_mix", "mu_min", "t_cover", "gamma", "eps")
N_BOOT = 300
BOOT_SEED = 20260713


def pooled() -> pd.DataFrame:
    main_df = pd.read_csv(REPO / "results/main/results_main.csv")
    gamma_df = pd.read_csv(REPO / "results/gamma/results_gamma.csv")
    cells = set(gamma_df["cell_id"].unique())
    shared = ["cell_id", "gamma", "eps", "t_mix", "mu_min", "t_cover",
              "difficulty", "censored"]
    return pd.concat([main_df[main_df["cell_id"].isin(cells)][shared],
                      gamma_df[shared]], ignore_index=True)


def xdc(df: pd.DataFrame):
    X = {k: df[k].to_numpy(dtype=float) for k in COLS}
    return X, df["difficulty"].to_numpy(dtype=float), df["censored"].to_numpy(bool)


def check_a_cluster_bootstrap(df: pd.DataFrame) -> dict:
    rng = rng_from(SeedSequence(BOOT_SEED))
    cells = sorted(df["cell_id"].unique())
    thetas = []
    for b in range(N_BOOT):
        pick = rng.choice(cells, size=len(cells), replace=True)
        rep = pd.concat([df[df["cell_id"] == c] for c in pick], ignore_index=True)
        X, d, cens = xdc(rep)
        try:
            thetas.append(fit_form("F1", X, d, cens)["params"][2])
        except Exception:
            continue
        if (b + 1) % 50 == 0:
            print(f"  bootstrap {b + 1}/{N_BOOT}", flush=True)
    thetas = np.array(thetas)
    lo, hi = np.percentile(thetas, [2.5, 97.5])
    return {"n_reps": len(thetas), "ci_lo": float(lo), "ci_hi": float(hi),
            "frac_ge_4": float((thetas >= 4.0).mean()),
            "excludes_4": bool(hi < 4.0)}


def check_b_logo(df: pd.DataFrame) -> list[dict]:
    out = []
    for drop in (0.85, 0.45):
        sub = df[~np.isclose(df["gamma"], drop)]
        X, d, cens = xdc(sub)
        prof = profile_theta(X, d, cens, theta_grid=np.arange(1.5, 5.51, 0.1))
        idx = int(np.argmin(np.abs(np.array(prof["theta_grid"]) - 4.0)))
        dnll4 = 2 * (prof["profile_nll"][idx] - min(prof["profile_nll"]))
        out.append({"dropped": drop, "ci_lo": prof["ci_lo"], "ci_hi": prof["ci_hi"],
                    "theta_hat": prof["theta_hat"], "dnll_at_4": float(dnll4),
                    "excludes_4": bool(prof["ci_hi"] < 4.0 and dnll4 > CHI2_95_DF1)})
        print(f"  LOGO drop {drop}: CI [{prof['ci_lo']:.1f}, {prof['ci_hi']:.1f}] "
              f"2dNLL(4)={dnll4:.1f}", flush=True)
    return out


def check_c_relative_eps(df: pd.DataFrame) -> dict:
    rows = []
    rhos = [0.0225, 0.032, 0.045]
    for (cell, gamma), sub in df.groupby(["cell_id", "gamma"]):
        sub = sub.sort_values("eps")
        le, ld = np.log(sub["eps"].values), np.log(sub["difficulty"].values)
        for rho in rhos:
            eps_abs = rho / (1.0 - gamma)
            if not (sub["eps"].min() <= eps_abs <= sub["eps"].max()):
                continue  # outside the measured range -- no extrapolation
            d = float(np.exp(np.interp(np.log(eps_abs), le, ld)))
            rows.append({"cell_id": cell, "gamma": gamma, "eps": rho,
                         "t_mix": sub["t_mix"].iloc[0], "mu_min": sub["mu_min"].iloc[0],
                         "t_cover": sub["t_cover"].iloc[0], "difficulty": d,
                         "censored": False})
    rel = pd.DataFrame(rows)
    X, d, cens = xdc(rel)
    prof = profile_theta(X, d, cens, theta_grid=np.arange(1.0, 6.01, 0.1))
    return {"n_rows": len(rel), "theta_hat": prof["theta_hat"],
            "ci_lo": prof["ci_lo"], "ci_hi": prof["ci_hi"],
            "excludes_4": bool(prof["ci_hi"] < 4.0),
            "statement": exclusion_statement(prof)}


def main() -> None:
    df = pooled()
    print("check A: cell-level cluster bootstrap", flush=True)
    a = check_a_cluster_bootstrap(df)
    print("check B: leave-one-gamma-out profiles", flush=True)
    b = check_b_logo(df)
    print("check C: relative-eps convention", flush=True)
    c = check_c_relative_eps(df)

    verdict = a["excludes_4"] and all(x["excludes_4"] for x in b) and c["excludes_4"]
    lines = [
        "# Theta robustness battery",
        "",
        "The pooled 140 rows share cells (5 gammas each) and seed curves (4 eps",
        "each); the profile-likelihood CI treats rows as independent. Three",
        "checks below re-derive the interval under conservative assumptions,",
        "all via the registered censored-likelihood fitter.",
        "",
        "## A. Cell-level cluster bootstrap (most conservative clustering)",
        f"- {a['n_reps']} replicates resampling the 7 cells with replacement;",
        f"- theta-hat 95% percentile CI: [{a['ci_lo']:.2f}, {a['ci_hi']:.2f}];",
        f"- fraction of replicates with theta >= 4: {a['frac_ge_4']:.3f};",
        f"- **excludes theta = 4: {'YES' if a['excludes_4'] else 'NO'}**.",
        "",
        "## B. Leave-one-gamma-out profiles",
    ]
    for x in b:
        lines.append(f"- drop gamma={x['dropped']}: profile CI [{x['ci_lo']:.1f}, "
                     f"{x['ci_hi']:.1f}], 2*dNLL at theta=4: {x['dnll_at_4']:.1f} "
                     f"(threshold {CHI2_95_DF1}) -> "
                     f"**excludes 4: {'YES' if x['excludes_4'] else 'NO'}**")
    lines += [
        "",
        "## C. Relative-eps convention (rho = eps*(1-gamma) held fixed)",
        f"- {c['n_rows']} interpolated observations at rho in {{0.0225, 0.032, 0.045}}"
        " (log-log interpolation within each (cell, gamma)'s measured range;"
        " no extrapolation);",
        f"- profile CI [{c['ci_lo']:.1f}, {c['ci_hi']:.1f}]; {c['statement']};",
        f"- **excludes theta = 4: {'YES' if c['excludes_4'] else 'NO'}**.",
        "",
        f"## Verdict: the exclusion of theta = 4 {'SURVIVES all three checks' if verdict else 'DOES NOT survive all checks -- see above'}.",
        "",
        "Note: under the relative-eps convention theta measures the horizon",
        "dependence at fixed relative accuracy; the registered absolute-eps",
        "convention remains the primary analysis, this is a sensitivity check.",
    ]
    (REPO / "docs/theta_robustness.md").write_text("\n".join(lines) + "\n",
                                                   encoding="utf-8")
    print(f"verdict: exclusion of 4 survives = {verdict}")
    print("wrote docs/theta_robustness.md")


if __name__ == "__main__":
    main()
