"""First-look analysis of the main sweep (exploratory tier, gamma_base only).

Runs the frozen Stage 9 procedures on results_main.csv with theta FIXED at 4
(pre-registered fallback: single gamma cannot identify theta; freed after the
Stage 8 gamma-sweep): F0-F3 censored fits, AIC/BIC, F0-vs-F1 LR test, 20-fold
holdout, burn-in share by eps, tightness constants. Writes docs/first_look.md.

PRELIMINARY by construction -- the registered final analysis re-runs all of
this on the full dataset (+ gamma rows, free theta) at the analysis freeze.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd
from numpy.random import SeedSequence

from qbound.analysis.fits import fit_form, lr_test_f0_vs_f1
from qbound.analysis.forms import FORMS, burn_in_share, f1_predict
from qbound.analysis.holdout import holdout_comparison

THETA_FALLBACK = 4.0
HOLDOUT_SEED = 20260706


def main() -> None:
    df = pd.read_csv(REPO / "results/main/results_main.csv")
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    d = df["difficulty"].to_numpy(dtype=float)
    censored = df["censored"].to_numpy(dtype=bool)
    cell_ids = df["cell_id"].to_numpy()

    lines = [
        "# First-look analysis (exploratory tier, gamma_base = 0.6, theta fixed at 4)",
        "",
        f"{df['cell_id'].nunique()} cells x {df['eps'].nunique()} eps = {len(df)} observations, "
        f"{int(censored.sum())} censored.",
        "",
        "## Fits (censored likelihood on log D, shared constants across eps)",
        "",
        "| form | params | sigma | NLL | AIC | BIC |",
        "|---|---|---|---|---|---|",
    ]
    fits = {}
    for name in FORMS:
        fits[name] = fit_form(name, X, d, censored, fix_theta=THETA_FALLBACK)
        f = fits[name]
        p_str = ", ".join(f"{v:.3f}" for v in f["params"])
        lines.append(f"| {name} | [{p_str}] | {f['sigma']:.3f} | {f['nll']:.1f} "
                     f"| {f['aic']:.1f} | {f['bic']:.1f} |")
        print(f"{name}: AIC {f['aic']:.1f}  sigma {f['sigma']:.3f}", flush=True)

    lr = lr_test_f0_vs_f1(fits["F0"], fits["F1"])
    lines += ["", f"F0 vs F1 (is the burn-in term real?): LR = {lr['lr_statistic']:.2f}, "
                  f"p = {lr['p_value']:.2e}", ""]
    print(f"LR F0 vs F1: {lr['lr_statistic']:.2f} (p={lr['p_value']:.2e})", flush=True)

    print("holdout (20 folds x 4 forms)...", flush=True)
    ho = holdout_comparison(X, d, censored, cell_ids, SeedSequence(HOLDOUT_SEED),
                            fix_theta=THETA_FALLBACK)
    lines += ["## Holdout (PRIMARY): median relative prediction error, 20 folds", "",
              "| form | median rel. error |", "|---|---|"]
    for name, r in sorted(ho.items(), key=lambda kv: kv[1]["median_rel_error"]):
        lines.append(f"| {name} | {r['median_rel_error']:.3f} |")
        print(f"holdout {name}: {r['median_rel_error']:.3f}", flush=True)

    lines += ["", "## F1 burn-in share by eps (fitted; the money-figure numbers)", "",
              "| eps | median share | IQR |", "|---|---|---|"]
    share = burn_in_share(fits["F1"]["params"], X)
    for eps in sorted(df["eps"].unique(), reverse=True):
        s = share[df["eps"].to_numpy() == eps]
        q1, q3 = np.percentile(s, [25, 75])
        lines.append(f"| {eps} | {np.median(s):.3f} | [{q1:.3f}, {q3:.3f}] |")

    pred = f1_predict(fits["F1"]["params"], X)
    tight = d[~censored] / pred[~censored]
    lines += ["", "## Tightness: empirical D / fitted-F1 prediction (uncensored)", "",
              f"median {np.median(tight):.3f}, "
              f"[10%, 90%] = [{np.percentile(tight, 10):.3f}, {np.percentile(tight, 90):.3f}]",
              "",
              "Interpretation guardrails: exploratory tier only; theta pinned at 4;",
              "claims per frozen templates only after the registered final analysis."]

    dest = REPO / "docs/first_look.md"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
