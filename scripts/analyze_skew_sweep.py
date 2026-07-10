"""EXPLORATORY skew-sweep analysis: mu_min exponent with bootstrap CI.

Per eps: fit log D vs log mu_min across (q, instance) points (mu_min exact per
point), slope = exponent; bootstrap 95% CI over instances (resampling instances,
matching the main analysis). The uniform-policy baseline points come from the
main sweep's skew-slice uniform cell (same graph seeds).

Outputs: results/skew/skew_sweep.csv, docs/skew_analysis.md (updated),
paper_assets/figures/fig5_skew.pdf (sweep + fitted slope + reference exponents).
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
from numpy.random import SeedSequence

from qbound.harness.manifest import Manifest
from qbound.measure import instance_difficulty
from qbound.seeds import rng_from

EPS_GRID = [0.30, 0.15, 0.08, 0.04]
N_BOOT = 2000


def collect() -> pd.DataFrame:
    manifest = Manifest(REPO / "results/skew/runs.jsonl")
    records = [r for r in manifest.records().values()
               if r["status"] == "done" and r["config"]["stage"] == "skew_sweep"]
    by_inst = defaultdict(list)
    for r in records:
        cfg = r["config"]
        by_inst[(cfg["policy"]["q"], cfg["instance"], cfg["mu_min_exact"])].append(r)
    rows = []
    for (q, inst, mu), runs in sorted(by_inst.items()):
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        curves, cps = [], None
        for r in runs:
            p = Path(r["output_path"])
            d = np.load(p if p.is_absolute() else REPO / p)
            curves.append(d["errors"])
            cps = d["checkpoints"]
        res = instance_difficulty(cps, np.vstack(curves), EPS_GRID)
        for eps in EPS_GRID:
            rows.append({"q": q, "instance": inst, "mu_min": mu, "eps": eps,
                         "difficulty": res[eps]["difficulty"],
                         "censored": res[eps]["censored"]})
    # uniform baseline (q = 1/k = 0.1 effective uniform? no -- uniform policy)
    main = pd.read_csv(REPO / "results/main/results_main.csv")
    uni = main[(main["tags"] == "skew") & (main["policy"] == "uniform")]
    for _, r in uni.iterrows():
        rows.append({"q": "uniform", "instance": -1, "mu_min": r["mu_min"],
                     "eps": r["eps"], "difficulty": r["difficulty"],
                     "censored": bool(r["censored"])})
    return pd.DataFrame(rows)


def exponent_with_ci(df: pd.DataFrame, eps: float, rng) -> dict:
    sub = df[(df["eps"] == eps) & (~df["censored"]) & (df["instance"] >= 0)]
    x, y = np.log(sub["mu_min"].values), np.log(sub["difficulty"].values)
    slope = np.polyfit(x, y, 1)[0]
    instances = sorted(sub["instance"].unique())
    boot = []
    for _ in range(N_BOOT):
        pick = rng.choice(instances, size=len(instances), replace=True)
        m = pd.concat([sub[sub["instance"] == i] for i in pick])
        if m["mu_min"].nunique() >= 3:
            boot.append(np.polyfit(np.log(m["mu_min"]), np.log(m["difficulty"]), 1)[0])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"eps": eps, "exponent": float(slope), "ci_lo": float(lo),
            "ci_hi": float(hi), "n_points": len(sub),
            "n_censored": int((df[(df["eps"] == eps) & (df["instance"] >= 0)]["censored"]).sum())}


def main() -> None:
    df = collect()
    df.to_csv(REPO / "results/skew/skew_sweep.csv", index=False)
    rng = rng_from(SeedSequence(20260711))
    stats = [exponent_with_ci(df, eps, rng) for eps in EPS_GRID]

    lines = [
        "# Skew analysis — EXPLORATORY mu_min exponent sweep (supersedes the",
        "single-level slice below; registered slice retained for the record)",
        "",
        "q in {0.20, 0.10, 0.05, 0.02, 0.01} x 3 instances at (N=500, k=10,",
        "p=0.05), N*k fixed; mu_min exact per point (range ~2 decades).",
        "Exponent = slope of log D vs log mu_min; 95% bootstrap CI over instances.",
        "",
        "| eps | exponent | 95% CI | points | censored |",
        "|---|---|---|---|---|",
    ]
    for s in stats:
        excl0 = "excludes 0" if s["ci_hi"] < 0 else "does NOT exclude 0"
        excl1 = "excludes -1" if s["ci_lo"] > -1 else "does NOT exclude -1"
        lines.append(f"| {s['eps']} | {s['exponent']:.3f} | [{s['ci_lo']:.3f}, "
                     f"{s['ci_hi']:.3f}] | {s['n_points']} | {s['n_censored']} |")
        print(f"eps={s['eps']}: exponent {s['exponent']:.3f} "
              f"[{s['ci_lo']:.3f}, {s['ci_hi']:.3f}] ({excl0}; {excl1})", flush=True)
    lines += ["", "Reference exponents: 0 = table-size-only scaling; "
              "-1 = pure 1/mu_min scaling. EXPLORATORY (post-registration extension).", ""]
    old = (REPO / "docs/skew_analysis.md").read_text(encoding="utf-8")
    (REPO / "docs/skew_analysis.md").write_text(
        "\n".join(lines) + "\n---\n\n" + old, encoding="utf-8")

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    colors = plt.cm.viridis(np.linspace(0.15, 0.85, len(EPS_GRID)))
    for c, eps in zip(colors, EPS_GRID):
        sub = df[(df["eps"] == eps) & (~df["censored"])]
        ax.scatter(sub["mu_min"], sub["difficulty"], s=20, color=c,
                   label=rf"$\varepsilon$={eps}")
        s = next(x for x in stats if x["eps"] == eps)
        xs = np.array([df["mu_min"].min(), df["mu_min"].max()])
        sub_i = sub[sub["instance"] >= 0]
        b = np.polyfit(np.log(sub_i["mu_min"]), np.log(sub_i["difficulty"]), 1)
        ax.plot(xs, np.exp(b[1]) * xs ** b[0], color=c, lw=1.2, alpha=0.7)
    mid = df[df["eps"] == 0.08]["difficulty"].median()
    xs = np.array([df["mu_min"].min(), df["mu_min"].max()])
    for ref, style in [(0.0, ":"), (-1.0, "--")]:
        ax.plot(xs, mid * (xs / np.median(df["mu_min"])) ** ref, color="gray",
                ls=style, lw=1, label=f"reference exponent {ref:.0f}")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel(r"$\mu_{\min}$ (exact)")
    ax.set_ylabel("difficulty (90%-reliable samples)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(True, which="both", alpha=0.2)
    fig.tight_layout()
    fig.savefig(REPO / "paper_assets/figures/fig5_skew.pdf")
    fig.savefig(REPO / "results/figures/fig5_skew_sweep.png", dpi=160)
    print("wrote skew sweep analysis + figure")


if __name__ == "__main__":
    main()
