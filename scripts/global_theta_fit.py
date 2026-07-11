"""Stage 8/9 — global fit with FREE theta + profile-likelihood CI (amendment A1).

Pools results_main.csv (gamma = 0.6) with results_gamma.csv (gamma in
{0.45, 0.5, 0.7, 0.85}) for the gamma-subgrid cells and fits every form with
theta free, then profiles theta for F1 and emits the mandatory
exclusion-statement phrasing. Run after aggregate_gamma.py.

Writes docs/theta_profile.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd

from qbound.analysis.fits import fit_form
from qbound.analysis.forms import FORMS
from qbound.analysis.profile import exclusion_statement, profile_theta

COLS = ("t_mix", "mu_min", "t_cover", "gamma", "eps")


def main() -> None:
    main_df = pd.read_csv(REPO / "results/main/results_main.csv")
    gamma_df = pd.read_csv(REPO / "results/gamma/results_gamma.csv")
    gamma_cells = set(gamma_df["cell_id"].unique())
    base = main_df[main_df["cell_id"].isin(gamma_cells)]
    shared = ["cell_id", "gamma", "eps", "t_mix", "mu_min", "t_cover",
              "difficulty", "censored"]
    df = pd.concat([base[shared], gamma_df[shared]], ignore_index=True)
    print(f"{df['cell_id'].nunique()} cells x {sorted(float(g) for g in df["gamma"].unique())} gammas "
          f"x {df['eps'].nunique()} eps = {len(df)} rows")

    X = {k: df[k].to_numpy(dtype=float) for k in COLS}
    d = df["difficulty"].to_numpy(dtype=float)
    cens = df["censored"].to_numpy(dtype=bool)

    lines = ["# Global fit with free theta (amendment A1)", "",
             f"{len(df)} observations across {sorted(float(g) for g in df["gamma"].unique())}.", "",
             "| form | params (last = theta unless fixed) | sigma | AIC |",
             "|---|---|---|---|"]
    for name in FORMS:
        fit = fit_form(name, X, d, cens)
        p_str = ", ".join(f"{v:.3f}" for v in fit["params"])
        lines.append(f"| {name} | [{p_str}] | {fit['sigma']:.3f} | {fit['aic']:.1f} |")
        print(f"{name}: params [{p_str}] AIC {fit['aic']:.1f}", flush=True)

    prof = profile_theta(X, d, cens, form_name="F1")
    stmt = exclusion_statement(prof)
    lines += ["", "## Theta profile (F1)", "",
              f"profile minimum at theta = {prof['theta_hat']:.1f}; "
              f"95% profile CI [{prof['ci_lo']:.1f}, {prof['ci_hi']:.1f}]", "",
              f"**Registered claim (mandatory phrasing):** {stmt}", "",
              "Reference exponents: 3, 4, 5 (bounds literature).", "",
              "| theta | 2*(NLL - min) |", "|---|---|"]
    nll = np.array(prof["profile_nll"])
    for t, v in zip(prof["theta_grid"], 2 * (nll - nll.min())):
        if float(t) % 0.5 == 0:
            lines.append(f"| {t:.1f} | {v:.2f} |")
    (REPO / "docs/theta_profile.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\ntheta_hat={prof['theta_hat']:.1f} CI=[{prof['ci_lo']:.1f}, {prof['ci_hi']:.1f}]")
    print(stmt)
    print("wrote docs/theta_profile.md")


if __name__ == "__main__":
    main()
