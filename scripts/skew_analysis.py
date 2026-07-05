"""Stage 7.1 — skew-slice discrimination (frozen prereg / spec 7.1).

At fixed (N, k, p) = (500, 10, 0.05), the skewed policy (q=0.02) moves mu_min
~1.5 decades while N*k is unchanged. Across {uniform, skewed}, the predictors
log mu_min and log(N*k) therefore diverge: if difficulty tracks mu_min, the
skew cell is ~30x harder; if it tracks table size, difficulty is unchanged.
Reports the difficulty ratio per eps and the implied mu_min exponent
(exponent -1 expected under 1/mu_min scaling; 0 under table-size scaling).

Writes docs/skew_analysis.md from results/main/results_main.csv.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd


def main() -> None:
    df = pd.read_csv(REPO / "results/main/results_main.csv")
    skew = df[df["tags"] == "skew"]
    uni = skew[skew["policy"] == "uniform"].set_index("eps")
    sk = skew[skew["policy"] == "skewed"].set_index("eps")
    mu_u = float(uni["mu_min"].iloc[0])
    mu_s = float(sk["mu_min"].iloc[0])
    dmu = np.log(mu_s) - np.log(mu_u)  # negative: skew starves the rare pair

    lines = [
        "# Skew-slice discrimination (Stage 7.1)",
        "",
        f"Cell (N=500, k=10, p=0.05); mu_min uniform = {mu_u:.3e}, "
        f"skewed q=0.02 = {mu_s:.3e} ({-dmu / np.log(10):.2f} decades); "
        "N*k identical by construction.",
        "",
        "| eps | D uniform | D skewed | ratio | implied mu_min exponent |",
        "|---|---|---|---|---|",
    ]
    exps = []
    for eps in sorted(uni.index, reverse=True):
        d_u, d_s = float(uni.loc[eps, "difficulty"]), float(sk.loc[eps, "difficulty"])
        ratio = d_s / d_u
        exponent = (np.log(d_s) - np.log(d_u)) / dmu
        exps.append(exponent)
        lines.append(f"| {eps} | {d_u:.3e} | {d_s:.3e} | {ratio:.1f}x | {exponent:.2f} |")
    lines += [
        "",
        f"Median implied exponent: {np.median(exps):.2f} "
        "(-1 = pure 1/mu_min scaling; 0 = table-size scaling).",
        "",
        "Reading: an exponent near -1 says difficulty follows the rarest pair's",
        "visit share, not the table size -- the predictors coincide everywhere",
        "else in the grid and only this slice separates them.",
    ]
    (REPO / "docs/skew_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[6:]))


if __name__ == "__main__":
    main()
