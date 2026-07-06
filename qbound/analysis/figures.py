"""Paper figures (spec Stage 9 figure list).

Each function renders one figure from committed result artifacts and returns
the matplotlib Figure; the driver (scripts/make_figures.py) saves PNGs under
results/figures/. Figure (vi), the horizon-exponent profile, requires the
gamma sweep and is rendered only when results/gamma/results_gamma.csv exists.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.random import SeedSequence

FAMILY_COLORS = {"main": "tab:blue", "anchor": "tab:red", "skew": "tab:green"}


def fig_cloud(repo: Path):
    """(i) mediator cloud: every instance on the (t_mix, mu_min) plane."""
    df = pd.read_csv(repo / "results/design/mediators.csv")
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    for tag, sub in df.groupby("tags"):
        ax.scatter(sub["t_mix"], sub["mu_min"], s=18, alpha=0.7,
                   c=FAMILY_COLORS.get(tag, "gray"),
                   label={"main": "WS block", "anchor": "barbell anchors",
                          "skew": "skew slice"}.get(tag, tag))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel(r"$t_{\mathrm{mix}}$ (exact)")
    ax.set_ylabel(r"$\mu_{\min}$ (exact)")
    ax.legend(frameon=False)
    ax.grid(True, which="both", alpha=0.2)
    fig.tight_layout()
    return fig


def fig_burn_in_share(repo: Path):
    """(ii) fitted F1 burn-in share vs eps, per cell (theta fixed at 4)."""
    from .fits import fit_form
    from .forms import burn_in_share

    df = pd.read_csv(repo / "results/main/results_main.csv")
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    d = df["difficulty"].to_numpy(dtype=float)
    cens = df["censored"].to_numpy(dtype=bool)
    fit = fit_form("F1", X, d, cens, fix_theta=4.0)
    df = df.assign(share=burn_in_share(fit["params"], X))

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    for cid, sub in df.groupby("cell_id"):
        sub = sub.sort_values("eps", ascending=False)
        color = FAMILY_COLORS.get(sub["tags"].iloc[0], "gray")
        ax.plot(sub["eps"], sub["share"], color=color, alpha=0.35, lw=1)
    for tag, sub in df.groupby("tags"):
        med = sub.groupby("eps")["share"].median().sort_index(ascending=False)
        ax.plot(med.index, med.values, color=FAMILY_COLORS.get(tag, "gray"),
                lw=2.8, marker="o",
                label={"main": "WS block", "anchor": "barbell anchors",
                       "skew": "skew slice"}.get(tag, tag))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.invert_xaxis()
    ax.set_xlabel(r"$\varepsilon$ (loose $\to$ tight)")
    ax.set_ylabel("fitted burn-in share of predicted difficulty")
    ax.legend(frameon=False)
    ax.grid(True, which="both", alpha=0.2)
    fig.tight_layout()
    return fig


def fig_holdout(repo: Path, n_folds: int = 20):
    """(iii) holdout comparison: fold errors per form (theta fixed at 4)."""
    from .holdout import holdout_comparison

    df = pd.read_csv(repo / "results/main/results_main.csv")
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    out = holdout_comparison(
        X, df["difficulty"].to_numpy(dtype=float),
        df["censored"].to_numpy(dtype=bool), df["cell_id"].to_numpy(),
        SeedSequence(20260706), n_folds=n_folds, fix_theta=4.0,
    )
    order = sorted(out, key=lambda f: out[f]["median_rel_error"])
    fig, ax = plt.subplots(figsize=(6.0, 4.4))
    for i, form in enumerate(order):
        errs = out[form]["fold_errors"]
        ax.scatter(np.full(len(errs), i) + np.linspace(-0.12, 0.12, len(errs)),
                   errs, s=14, alpha=0.6, color="tab:blue")
        ax.hlines(out[form]["median_rel_error"], i - 0.25, i + 0.25,
                  color="black", lw=2.5)
    ax.set_xticks(range(len(order)), order)
    ax.set_yscale("log")
    ax.set_ylabel("held-out median relative error (per fold)")
    ax.grid(True, axis="y", which="both", alpha=0.2)
    fig.tight_layout()
    rows = [{"form": f, "median_rel_error": out[f]["median_rel_error"],
             "fold_errors": out[f]["fold_errors"]} for f in order]
    pd.DataFrame(rows).to_csv(repo / "results/main/holdout_folds.csv", index=False)
    return fig


def fig_matched_pairs(repo: Path):
    """(iv) matched-pair difficulty ratios vs eps, with the equivalence margin."""
    df = pd.read_csv(repo / "results/matched/pair_table.csv")
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.axhspan(0.8, 1.25, color="tab:green", alpha=0.12,
               label="equivalence margin")
    ax.axhline(1.0, color="gray", lw=0.8, ls="--")
    for pid, sub in df.groupby("pair_id"):
        sub = sub.sort_values("eps", ascending=False)
        ax.plot(sub["eps"], sub["ratio_k6_over_k10"], marker="o", ms=4,
                lw=1.2, alpha=0.8, label=f"pair {pid}")
        for _, r in sub.iterrows():
            if r["equivalent"]:
                ax.plot(r["eps"], r["ratio_k6_over_k10"], marker="o", ms=8,
                        mfc="none", mec="black", mew=1.2)
    ax.set_xscale("log"); ax.invert_xaxis()
    ax.set_xlabel(r"$\varepsilon$ (loose $\to$ tight)")
    ax.set_ylabel("difficulty ratio  $D_{k=6}\\,/\\,D_{k=10}$")
    ax.legend(frameon=False, ncol=2, fontsize=8)
    ax.grid(True, which="both", alpha=0.2)
    fig.tight_layout()
    return fig


def fig_skew(repo: Path):
    """(v) skew slice: difficulty vs eps, uniform vs starved policy."""
    df = pd.read_csv(repo / "results/main/results_main.csv")
    sk = df[df["tags"] == "skew"]
    fig, ax = plt.subplots(figsize=(6.0, 4.4))
    for pol, sub in sk.groupby("policy"):
        sub = sub.sort_values("eps", ascending=False)
        ax.errorbar(sub["eps"], sub["difficulty"],
                    yerr=[sub["difficulty"] - sub["ci_lo"],
                          sub["ci_hi"] - sub["difficulty"]],
                    marker="o", ms=4, lw=1.5, capsize=2,
                    label=f"{pol} policy" + (" (q=0.02)" if pol == "skewed" else ""))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.invert_xaxis()
    ax.set_xlabel(r"$\varepsilon$ (loose $\to$ tight)")
    ax.set_ylabel("difficulty (samples, 90%-reliable)")
    ax.set_title(r"same graph, same $N\times k$: $\mu_{\min}$ down 32x, "
                 r"difficulty up 6-7x", fontsize=10)
    ax.legend(frameon=False)
    ax.grid(True, which="both", alpha=0.2)
    fig.tight_layout()
    return fig


def fig_theta_profile(repo: Path):
    """(vi) horizon-exponent profile; only after the gamma sweep."""
    gamma_csv = repo / "results/gamma/results_gamma.csv"
    if not gamma_csv.exists():
        return None
    from .profile import profile_theta

    main_df = pd.read_csv(repo / "results/main/results_main.csv")
    gamma_df = pd.read_csv(gamma_csv)
    cells = set(gamma_df["cell_id"].unique())
    shared = ["cell_id", "gamma", "eps", "t_mix", "mu_min", "t_cover",
              "difficulty", "censored"]
    df = pd.concat([main_df[main_df["cell_id"].isin(cells)][shared],
                    gamma_df[shared]], ignore_index=True)
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    prof = profile_theta(X, df["difficulty"].to_numpy(dtype=float),
                         df["censored"].to_numpy(dtype=bool))
    nll = np.array(prof["profile_nll"])
    fig, ax = plt.subplots(figsize=(6.0, 4.4))
    ax.plot(prof["theta_grid"], 2 * (nll - nll.min()), lw=1.8)
    ax.axhline(3.841, color="tab:red", ls="--", lw=1,
               label=r"$\chi^2_{1,0.95}$")
    for ref in (3, 4, 5):
        ax.axvline(ref, color="gray", lw=0.7, ls=":")
    ax.set_xlabel(r"horizon exponent $\theta$")
    ax.set_ylabel(r"$2\,(\mathrm{NLL}(\theta) - \min \mathrm{NLL})$")
    ax.set_ylim(0, 20)
    ax.legend(frameon=False)
    ax.grid(True, alpha=0.2)
    fig.tight_layout()
    return fig
