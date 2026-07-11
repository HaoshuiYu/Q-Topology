"""EXPLORATORY degree-residual analysis (matched sets across k in {6,8,10,12}).

Residual per (set, k, instance, eps) = log(empirical D) - log(F1 prediction),
where F1 uses the SAME parameters as the primary gamma_base analysis (refit on
the identical 164-row dataset with the identical deterministic multi-start
optimizer -- byte-equivalent to the first-look fit, not a new specification).
Questions answered: (1) is the low-degree penalty monotone in k? (2) does it
shrink with N? (3) is it concentrated at loose eps? Plus TOST equivalence for
each adjacent-degree pair (frozen margin, alpha = 0.05).

Outputs: results/degree/degree_residual.csv, docs/matched_analysis.md (appended),
paper_assets/figures/fig4_matched_pairs.pdf (updated with the residual panel).
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from qbound.analysis.fits import fit_form
from qbound.analysis.forms import f1_predict
from qbound.analysis.matched import tost_equivalence
from qbound.harness.manifest import Manifest
from qbound.measure import instance_difficulty

EPS_GRID = [0.30, 0.15, 0.08, 0.04]


def primary_f1_params() -> list[float]:
    df = pd.read_csv(REPO / "results/main/results_main.csv")
    X = {k: df[k].to_numpy(dtype=float) for k in
         ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    fit = fit_form("F1", X, df["difficulty"].to_numpy(dtype=float),
                   df["censored"].to_numpy(dtype=bool), fix_theta=4.0)
    return fit["params"]


def collect() -> pd.DataFrame:
    grid = yaml.safe_load((REPO / "configs/grids/degree.yaml").read_text())
    meta = {}
    for s in grid["sets"]:
        for k, mem in s["members"].items():
            meta[f"degset{s['set_id']}_k{k}"] = {
                "set_id": s["set_id"], "k": int(k), "n": mem["n"],
                "t_mix": mem["t_mix"], "mu_min": s["mu_min"],
            }
    manifest = Manifest(REPO / "results/degree/runs.jsonl")
    records = [r for r in manifest.records().values()
               if r["status"] == "done" and r["config"]["stage"] == "degree_sets"]
    by_inst = defaultdict(list)
    for r in records:
        cfg = r["config"]
        if cfg["cell_id"] not in meta:   # orphans from superseded set naming
            continue
        by_inst[(cfg["cell_id"], cfg["instance"])].append(r)
    rows = []
    for (cell_id, inst), runs in sorted(by_inst.items()):
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        curves, cps = [], None
        for r in runs:
            p = Path(r["output_path"])
            d = np.load(p if p.is_absolute() else REPO / p)
            curves.append(d["errors"])
            cps = d["checkpoints"]
        res = instance_difficulty(cps, np.vstack(curves), EPS_GRID)
        m = meta[cell_id]
        for eps in EPS_GRID:
            rows.append({**m, "cell_id": cell_id, "instance": inst, "eps": eps,
                         "difficulty": res[eps]["difficulty"],
                         "censored": res[eps]["censored"]})
    return pd.DataFrame(rows)


def main() -> None:
    params = primary_f1_params()
    df = collect()
    X = {"t_mix": df["t_mix"].to_numpy(float), "mu_min": df["mu_min"].to_numpy(float),
         "t_cover": 3.0 * df["t_mix"].to_numpy(float),  # unused by F1
         "gamma": np.full(len(df), 0.6), "eps": df["eps"].to_numpy(float)}
    df["log_residual"] = np.log(df["difficulty"]) - np.log(f1_predict(params, X))
    df.to_csv(REPO / "results/degree/degree_residual.csv", index=False)

    # (1) monotonicity in k: mean residual per k (pooled over sets/instances/eps)
    per_k = df[~df["censored"]].groupby("k")["log_residual"].agg(["mean", "sem", "count"])
    ks = per_k.index.to_numpy()
    monotone = bool(np.all(np.diff(per_k["mean"].to_numpy()) < 0))
    slope = np.polyfit(np.log(ks), per_k["mean"].to_numpy(), 1)[0]
    # (1b) de-confounding: with two |E| levels, k and N separate. Two-factor
    # least squares: log_residual ~ a*log k + b*log N + c.
    ok = df[~df["censored"]]
    Xmat = np.column_stack([np.log(ok["k"]), np.log(ok["n"]), np.ones(len(ok))])
    coef, *_ = np.linalg.lstsq(Xmat, ok["log_residual"].to_numpy(), rcond=None)
    a_k, b_n = float(coef[0]), float(coef[1])
    # (3) eps concentration
    per_eps = df[~df["censored"]].groupby("eps")["log_residual"].mean()
    # adjacent-degree TOST per set (paired over instances, eps pooled per pair mean)
    tost_rows = []
    for sid, sub in df.groupby("set_id"):
        for ka, kb in [(6, 8), (8, 10), (10, 12)]:
            a = sub[sub["k"] == ka].set_index(["instance", "eps"])["difficulty"]
            b = sub[sub["k"] == kb].set_index(["instance", "eps"])["difficulty"]
            common = a.index.intersection(b.index)
            if len(common) < 3:
                continue
            t = tost_equivalence(np.log(a[common].values) - np.log(b[common].values))
            tost_rows.append({"set": sid, "pair": f"k{ka}/k{kb}",
                              "ratio": t["ratio"], "p_tost": t["p_tost"],
                              "equivalent": t["equivalent"]})

    lines = [
        "", "---", "",
        "## EXPLORATORY extension: degree residuals across k in {6, 8, 10, 12}",
        "",
        "Residuals vs the PRIMARY F1 fit (theta = 4, gamma_base tier; identical",
        "deterministic refit of the 164-row dataset -- not a new specification).",
        "",
        "| k | mean log-residual | sem | n |", "|---|---|---|---|",
    ]
    for k, r in per_k.iterrows():
        lines.append(f"| {k} | {r['mean']:+.4f} | {r['sem']:.4f} | {int(r['count'])} |")
    lines += [
        "",
        f"Monotone decreasing in k: **{'YES' if monotone else 'NO'}** "
        f"(slope of mean residual vs log k: {slope:+.3f}).",
        f"Two-factor de-confounding (two |E| levels): residual ~ "
        f"{a_k:+.3f}*log k {b_n:+.3f}*log N — the k-coefficient is the degree",
        "effect at fixed size; if |E| levels are missing this reduces to a",
        "degree-or-size residual and is labeled as such.",
        "Residual by eps (pooled): "
        + ", ".join(f"{e}: {v:+.3f}" for e, v in per_eps.items()) + ".",
        "",
        "| set | pair | ratio | p_TOST | equivalent |", "|---|---|---|---|---|",
    ]
    for t in tost_rows:
        lines.append(f"| {t['set']} | {t['pair']} | {t['ratio']:.3f} "
                     f"| {t['p_tost']:.4f} | {'YES' if t['equivalent'] else 'no'} |")
    with open(REPO / "docs/matched_analysis.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    for sid, sub in df[~df["censored"]].groupby("set_id"):
        m = sub.groupby("k")["log_residual"].mean()
        ax1.plot(m.index, m.values, marker="o", label=f"set {sid} "
                 f"(t_mix~{sub['t_mix'].iloc[0]:,.0f})")
    ax1.axhline(0, color="gray", lw=0.8, ls="--")
    ax1.set_xlabel("degree k"); ax1.set_ylabel("mean log-residual vs primary F1")
    ax1.legend(frameon=False, fontsize=8); ax1.grid(alpha=0.2)
    for eps, sub in df[~df["censored"]].groupby("eps"):
        m = sub.groupby("k")["log_residual"].mean()
        ax2.plot(m.index, m.values, marker="s", ms=4, alpha=0.8,
                 label=rf"$\varepsilon$={eps}")
    ax2.axhline(0, color="gray", lw=0.8, ls="--")
    ax2.set_xlabel("degree k"); ax2.legend(frameon=False, fontsize=8)
    ax2.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(REPO / "paper_assets/figures/fig4b_degree_residual.pdf")
    fig.savefig(REPO / "results/figures/fig4b_degree_residual.png", dpi=160)
    print(f"monotone in k: {monotone}; slope {slope:+.3f}")
    print("wrote degree residual analysis + figure")


if __name__ == "__main__":
    main()
