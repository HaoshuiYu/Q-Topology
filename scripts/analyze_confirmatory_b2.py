"""Stage 7.2 B' analysis: first-crossing sample sizes under the theorem rate.

For each (cell, eps) ladder batch (stage confirmatory_b2, T = 3 x forecast x 4^j):
pool the 30 seed curves, test whether the 90%-quantile crosses eps, and report
the smallest T that crosses -- the empirical self-consistent sample size for the
theorem's schedule shape -- next to the exploratory-tier difficulty.

Writes results/confirmatory/b2_table.csv + docs/confirmatory_b2.md.
Run after the B' ladder finishes.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd

from qbound.harness.manifest import Manifest
from qbound.measure import crossing_time, quantile_curve

EPS_TIERS = [0.15, 0.04]


def main() -> None:
    manifest = Manifest(REPO / "results/confirmatory/runs.jsonl")
    records = [r for r in manifest.records().values()
               if r["status"] == "done" and r["config"]["stage"] == "confirmatory_b2"]
    # batches keyed by (cell, t_cap); each holds 30 seeds
    by_batch = defaultdict(list)
    for r in records:
        cfg = r["config"]
        by_batch[(cfg["cell_id"], cfg["t_cap"])].append(r)

    expl = pd.read_csv(REPO / "results/main/results_main.csv").set_index(
        ["cell_id", "eps"]
    )

    rows = []
    for (cell_id, t_cap), runs in sorted(by_batch.items()):
        if len(runs) < 30:
            print(f"skipping incomplete batch {cell_id} T={t_cap:.2e} "
                  f"({len(runs)}/30 seeds)", flush=True)
            continue
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        curves, checkpoints = [], None
        for r in runs:
            p = Path(r["output_path"])
            data = np.load(p if p.is_absolute() else REPO / p)
            curves.append(data["errors"])
            checkpoints = data["checkpoints"]
        q = quantile_curve(np.vstack(curves))
        for eps in EPS_TIERS:
            d, censored = crossing_time(checkpoints, q, eps)
            rows.append({
                "cell_id": cell_id, "t_cap": t_cap, "eps": eps,
                "alpha": runs[0]["config"]["alpha"],
                "crossed": not censored,
                "d_theorem_rate": d if not censored else np.nan,
            })

    df = pd.DataFrame(rows)
    df.to_csv(REPO / "results/confirmatory/b2_table.csv", index=False)

    lines = [
        "# Confirmatory B': first crossings under the theorem rate",
        "",
        "Smallest ladder T whose 90%-quantile crosses each eps; compared with the",
        "exploratory (poly-schedule) difficulty for the same cell and eps.",
        "",
        "TWO DISTINCT MULTIPLIERS -- baselines stated explicitly:",
        "(1) ladder rungs are 4^j x the Option-B base budget T0 = 3 x the F1",
        "forecast at the target eps (so j=4 means 256 x T0);",
        "(2) the 'overhead' column compares the theorem-rate first-crossing",
        "sample count against the POLYNOMIAL schedule's measured difficulty at",
        "the same (cell, eps) -- a different, smaller baseline. E.g. a j=4",
        "crossing can be 256x T0 yet only ~5x the polynomial difficulty.",
        "",
        "| cell | eps | D poly (exploratory) | first-crossing D (theorem rate) | overhead |",
        "|---|---|---|---|---|",
    ]
    for (cell_id, eps), sub in df[df["crossed"]].groupby(["cell_id", "eps"]):
        d_theo = float(sub["d_theorem_rate"].min())
        try:
            d_poly = float(expl.loc[(cell_id, eps), "difficulty"])
        except KeyError:
            continue
        lines.append(f"| {cell_id} | {eps} | {d_poly:.3e} | {d_theo:.3e} "
                     f"| {d_theo / d_poly:.1f}x |")
    never = df.groupby(["cell_id", "eps"])["crossed"].any()
    for (cell_id, eps), crossed in never.items():
        if not crossed:
            lines.append(f"| {cell_id} | {eps} | - | never crossed within the ladder | - |")
    lines += [
        "",
        "Reading: the overhead column is the empirical price of the theorem's",
        "constant-rate schedule relative to the polynomial schedule at equal",
        "reliability; 'never crossed' rows bound it below by the largest ladder T.",
    ]
    (REPO / "docs/confirmatory_b2.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote docs/confirmatory_b2.md ({int(df['crossed'].sum())} crossings)")


if __name__ == "__main__":
    main()
