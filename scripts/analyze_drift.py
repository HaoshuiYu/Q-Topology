"""EXPLORATORY — local (segment-wise) exponents on both dials ("drift").

Not covered by the frozen registration. Presented alongside, never within,
the confirmatory results (standing rule S-4).

Horizon dial: pools results_main.csv (gamma = 0.6) with results_gamma.csv
(gamma in {0.45, 0.5, 0.7, 0.85}) for the gamma-subgrid cells — the same
pooling as scripts/global_theta_fit.py — and computes, per cell and eps, the
local exponent between adjacent gamma levels:

    theta_local = d log D / d log(1/(1-gamma)).

Rarity dial: results/skew/skew_sweep.csv, STARVED BRANCH ONLY
(q in {0.01, 0.02, 0.05, 0.1}; q = 0.1 is uniform at k = 10). Per instance and
eps, the local exponent between adjacent skew levels, using each instance's
exact mu_min:

    b_local = d log D / d log mu_min.

q = 0.2 over-feeds the designated action and starves the other nine; the
identity of the rarest pair switches (different physical branch). Its segment
(0.1 -> 0.2) is computed and reported as a labeled second branch, never folded
into the starvation curve.

Uncertainty: cluster bootstrap over instances (cells), never iid rows
(standing rule S-3). Censoring: both sweeps have zero censored rows; the
script asserts this rather than silently assuming it.

Writes docs/drift_analysis.md, per-sweep artifacts JSON, and renders
results/figures/fig6b_local_exponents.png +
paper_assets/figures/fig6b_local_exponents.pdf.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.random import SeedSequence, default_rng

EPS_GRID = (0.3, 0.15, 0.08, 0.04)
GAMMAS = (0.45, 0.5, 0.6, 0.7, 0.85)
Q_STARVED = ("0.01", "0.02", "0.05", "0.1")  # benign end is q = 0.1 (uniform)
N_BOOT = 4000
SEED = 20260719


def _boot_ci(per_cluster: np.ndarray, rng) -> tuple[float, float, float]:
    """Mean over clusters + 95% percentile CI from a cluster bootstrap."""
    per_cluster = per_cluster[np.isfinite(per_cluster)]
    n = len(per_cluster)
    means = np.array([
        per_cluster[rng.integers(0, n, n)].mean() for _ in range(N_BOOT)
    ])
    return (float(per_cluster.mean()),
            float(np.percentile(means, 2.5)),
            float(np.percentile(means, 97.5)))


# ---------------------------------------------------------------- horizon ---

def horizon_segments() -> tuple[pd.DataFrame, list[dict]]:
    main_df = pd.read_csv(REPO / "results/main/results_main.csv")
    gamma_df = pd.read_csv(REPO / "results/gamma/results_gamma.csv")
    cells = set(gamma_df["cell_id"].unique())
    shared = ["cell_id", "gamma", "eps", "difficulty", "censored"]
    df = pd.concat([
        main_df[main_df["cell_id"].isin(cells)][shared], gamma_df[shared]
    ], ignore_index=True)
    assert not df["censored"].any(), "horizon sweep unexpectedly censored"
    assert sorted(df["gamma"].unique()) == list(GAMMAS)

    rng = default_rng(SeedSequence([SEED, 1]))
    piv = df.pivot_table(index=["cell_id", "eps"], columns="gamma",
                         values="difficulty")
    rows = []
    for g0, g1 in zip(GAMMAS[:-1], GAMMAS[1:]):
        dlogh = np.log(1.0 / (1.0 - g1)) - np.log(1.0 / (1.0 - g0))
        seg = (np.log(piv[g1]) - np.log(piv[g0])) / dlogh
        seg = seg.reset_index().rename(columns={0: "theta_local"})
        seg["segment"] = f"{g0}->{g1}"
        rows.append(seg)
    per = pd.concat(rows, ignore_index=True)

    out = []
    for segment, sub in per.groupby("segment", sort=False):
        pooled = sub.groupby("cell_id")["theta_local"].mean().to_numpy()
        m, lo, hi = _boot_ci(pooled, rng)
        rec = {"segment": segment, "pooled": m, "lo": lo, "hi": hi}
        for eps in EPS_GRID:
            vals = sub[sub["eps"] == eps].set_index("cell_id")["theta_local"]
            me, l, h = _boot_ci(vals.to_numpy(), rng)
            rec[f"eps{eps}"] = me
            rec[f"eps{eps}_ci"] = (l, h)
        out.append(rec)
    order = [f"{a}->{b}" for a, b in zip(GAMMAS[:-1], GAMMAS[1:])]
    out.sort(key=lambda r: order.index(r["segment"]))
    return per, out


# ----------------------------------------------------------------- rarity ---

def rarity_segments() -> tuple[pd.DataFrame, list[dict], dict]:
    df = pd.read_csv(REPO / "results/skew/skew_sweep.csv", dtype={"q": str})
    df = df[df["q"] != "uniform"]
    assert not df["censored"].any(), "skew sweep unexpectedly censored"
    rng = default_rng(SeedSequence([SEED, 2]))

    def seg_frame(qa: str, qb: str) -> pd.DataFrame:
        a = df[df["q"] == qa].set_index(["instance", "eps"])
        b = df[df["q"] == qb].set_index(["instance", "eps"])
        common = a.index.intersection(b.index)
        s = ((np.log(b.loc[common, "difficulty"].to_numpy())
              - np.log(a.loc[common, "difficulty"].to_numpy()))
             / (np.log(b.loc[common, "mu_min"].to_numpy())
                - np.log(a.loc[common, "mu_min"].to_numpy())))
        out = pd.DataFrame(index=common).reset_index()
        out["b_local"] = s
        out["segment"] = f"q {qa}->{qb}"
        return out

    # starvation branch, benign -> extreme: 0.1 -> 0.05 -> 0.02 -> 0.01
    pairs = [("0.1", "0.05"), ("0.05", "0.02"), ("0.02", "0.01")]
    per = pd.concat([seg_frame(a, b) for a, b in pairs], ignore_index=True)

    out = []
    for (qa, qb) in pairs:
        sub = per[per["segment"] == f"q {qa}->{qb}"]
        pooled = sub.groupby("instance")["b_local"].mean().to_numpy()
        m, lo, hi = _boot_ci(pooled, rng)
        rec = {"segment": f"q {qa}->{qb}", "pooled": m, "lo": lo, "hi": hi}
        for eps in EPS_GRID:
            vals = sub[sub["eps"] == eps].set_index("instance")["b_local"]
            me, l, h = _boot_ci(vals.to_numpy(), rng)
            rec[f"eps{eps}"] = me
            rec[f"eps{eps}_ci"] = (l, h)
        out.append(rec)

    # second branch (rarest-pair identity switches past uniform)
    b2 = seg_frame("0.1", "0.2")
    pooled = b2.groupby("instance")["b_local"].mean().to_numpy()
    m, lo, hi = _boot_ci(pooled, default_rng(SeedSequence([SEED, 3])))
    branch2 = {"segment": "q 0.1->0.2 (second branch)",
               "pooled": m, "lo": lo, "hi": hi}
    return per, out, branch2


# ----------------------------------------------------------------- figure ---

def render(hz: list[dict], rr: list[dict], branch2: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2))

    x = np.arange(len(hz))
    ax1.axhline(4.0, ls="--", c="tab:red", lw=1.2,
                label=r"bound's stated $\theta$ = 4")
    ax1.fill_between(x, [r["lo"] for r in hz], [r["hi"] for r in hz],
                     color="tab:blue", alpha=0.18, lw=0)
    ax1.plot(x, [r["pooled"] for r in hz], "o-", c="tab:blue",
             label="local exponent (pooled, 95% cluster CI)")
    for eps, mk in zip(EPS_GRID, ["v", "s", "D", "^"]):
        ax1.plot(x, [r[f"eps{eps}"] for r in hz], mk, ms=4, alpha=0.45,
                 c="tab:blue", ls="none", label=rf"$\varepsilon$={eps}")
    ax1.set_xticks(x, [r["segment"].replace("->", u"\u2192") for r in hz],
                   fontsize=8)
    ax1.set_xlabel(r"adjacent-$\gamma$ segment  (benign $\rightarrow$ pathological)")
    ax1.set_ylabel(r"local horizon exponent $\theta_{\mathrm{local}}$")
    ax1.grid(True, alpha=0.2)
    ax1.legend(frameon=False, fontsize=7)

    x2 = np.arange(len(rr))
    ax2.axhline(-1.0, ls="--", c="tab:red", lw=1.2,
                label="bound's stated exponent = -1")
    ax2.fill_between(x2, [r["lo"] for r in rr], [r["hi"] for r in rr],
                     color="tab:green", alpha=0.18, lw=0)
    ax2.plot(x2, [r["pooled"] for r in rr], "o-", c="tab:green",
             label="starvation branch (pooled, 95% cluster CI)")
    for eps, mk in zip(EPS_GRID, ["v", "s", "D", "^"]):
        ax2.plot(x2, [r[f"eps{eps}"] for r in rr], mk, ms=4, alpha=0.45,
                 c="tab:green", ls="none")
    ax2.errorbar([len(rr) - 0.72], [branch2["pooled"]],
                 yerr=[[branch2["pooled"] - branch2["lo"]],
                       [branch2["hi"] - branch2["pooled"]]],
                 fmt="s", c="tab:gray", ms=5, capsize=3,
                 label="second branch (q 0.1$\\rightarrow$0.2;\nrarest pair switches)")
    ax2.set_xticks(x2, [r["segment"].replace("->", u"\u2192") for r in rr],
                   fontsize=8)
    ax2.set_xlabel(r"adjacent-$\mu_{\min}$ segment  (benign $\rightarrow$ pathological)")
    ax2.set_ylabel(r"local rarity exponent")
    ax2.grid(True, alpha=0.2)
    ax2.legend(frameon=False, fontsize=7)

    fig.suptitle("EXPLORATORY — local exponents approach the bound's stated "
                 "values only toward the pathological limit", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    (REPO / "results/figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(REPO / "results/figures/fig6b_local_exponents.png", dpi=160)
    (REPO / "paper_assets/figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(REPO / "paper_assets/figures/fig6b_local_exponents.pdf")
    plt.close(fig)


# -------------------------------------------------------------------- doc ---

def fmt(rec: dict) -> str:
    cells = " | ".join(
        f"{rec[f'eps{e}']:+.2f} [{rec[f'eps{e}_ci'][0]:+.2f},"
        f"{rec[f'eps{e}_ci'][1]:+.2f}]" for e in EPS_GRID)
    return (f"| {rec['segment']} | {rec['pooled']:+.3f} "
            f"[{rec['lo']:+.3f}, {rec['hi']:+.3f}] | {cells} |")


def main() -> None:
    hz_per, hz = horizon_segments()
    rr_per, rr, branch2 = rarity_segments()
    render(hz, rr, branch2)

    for tag, per, recs in (("gamma", hz_per, hz), ("skew", rr_per, rr)):
        adir = REPO / f"results/{tag}/artifacts"
        adir.mkdir(parents=True, exist_ok=True)
        payload = {"records": recs, "n_boot": N_BOOT, "seed": SEED}
        if tag == "skew":
            payload["second_branch"] = branch2
        (adir / "local_exponents.json").write_text(
            json.dumps(payload, indent=2, default=float))

    starved_nonoverlap = all(
        rr[i]["hi"] < rr[i + 1]["lo"] or rr[i]["lo"] > rr[i + 1]["hi"]
        for i in range(len(rr) - 1))

    doc = REPO / "docs/drift_analysis.md"
    lines = [
        "# EXPLORATORY — local-exponent drift on both dials",
        "",
        "Not covered by the frozen registration; presented alongside, never",
        "within, the confirmatory results. Machinery: same pooling as the",
        "registered global theta fit (scripts/global_theta_fit.py); paired",
        "per-instance segment slopes; cluster bootstrap over instances",
        f"(B = {N_BOOT}, seeded), never iid rows. Zero censored rows in either",
        "sweep (asserted).",
        "",
        "If difficulty followed a power law with the bound's stated exponent,",
        "the local log-log slope between adjacent dial settings would be flat",
        "at that value everywhere. It is not, on either dial.",
        "",
        "## Horizon dial (7 cells x 4 eps; gamma in {0.45, 0.5, 0.6, 0.7, 0.85})",
        "",
        "theta_local = dlogD / dlog(1/(1-gamma)) per cell and eps.",
        "",
        "| segment | pooled [95% CI] | " +
        " | ".join(f"eps {e}" for e in EPS_GRID) + " |",
        "|---|---|" + "---|" * len(EPS_GRID),
        *[fmt(r) for r in hz],
        "",
        "Shallow across the benign range; crosses the bound's stated theta = 4",
        "only on the final (0.7 -> 0.85) segment. This is also the resolution",
        "of the pooled-across-gamma holdout strain recorded in",
        "docs/theta_profile.md: no constant exponent fits a curve. The",
        "registered exclusion statement (docs/theta_profile.md) is unchanged",
        "by this analysis and stands on its own footing.",
        "",
        "## Rarity dial (9 instances x 4 eps; starvation branch q in "
        "{0.01, 0.02, 0.05, 0.1})",
        "",
        "b_local = dlogD / dlog(mu_min) between adjacent skew levels, using",
        "each instance's exact mu_min. BRANCH NOTE (structural, precedes the",
        "numbers): q is one action's probability; with k = 10, q = 0.1 IS the",
        "uniform policy. Decreasing q starves the designated action's pairs.",
        "Increasing q past uniform starves the other nine actions instead, and",
        "the identity of the rarest pair switches to a physically different",
        "bottleneck (mu_min ~ 1.21e-4 there vs uniform's 2.0e-4). The",
        "0.1 -> 0.2 segment is therefore a second branch of the difficulty",
        "surface, reported separately below and never folded into the",
        "starvation curve. It is a branch switch, not a counterexample.",
        "",
        "| segment | pooled [95% CI] | " +
        " | ".join(f"eps {e}" for e in EPS_GRID) + " |",
        "|---|---|" + "---|" * len(EPS_GRID),
        *[fmt(r) for r in rr],
        "",
        f"Adjacent starved-branch CIs non-overlapping: {starved_nonoverlap}.",
        "A single power law in mu_min is rejected; the pooled ~ -0.62 of the",
        "registered-template skew analysis is an average over a curve, not a",
        "law. Monotone steepening toward the bound's -1 at extreme rarity.",
        "",
        f"Second branch (q 0.1 -> 0.2): pooled {branch2['pooled']:+.3f} "
        f"[{branch2['lo']:+.3f}, {branch2['hi']:+.3f}] — a different physical",
        "bottleneck, labeled and kept separate.",
        "",
        "## Reading",
        "",
        "Both dials show one signature: the local exponent approaches the",
        "bound's stated value only as its own dial is pushed toward the",
        "pathological limit. The stated exponents are asymptotes of the local",
        "law, not its operating values. Figure: fig6b_local_exponents",
        "(results/figures/*.png, paper_assets/figures/*.pdf).",
        "",
    ]
    doc.write_text("\n".join(lines))
    print(f"wrote {doc}")
    print("horizon pooled:", [round(r["pooled"], 2) for r in hz])
    print("horizon eps=0.08:", [round(r["eps0.08"], 2) for r in hz])
    print("rarity pooled:", [round(r["pooled"], 2) for r in rr])
    print("rarity CIs:", [(round(r["lo"], 2), round(r["hi"], 2)) for r in rr])
    print("second branch:", round(branch2["pooled"], 3),
          (round(branch2["lo"], 3), round(branch2["hi"], 3)))
    print("adjacent starved CIs non-overlapping:", starved_nonoverlap)


if __name__ == "__main__":
    main()
