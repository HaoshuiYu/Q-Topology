"""Stage 6 analysis: matched-pair equivalence verdicts (AM-2 design).

Per pair and per eps: difficulty for each member from its pooled seed curves
(quantile-at-T per instance), paired log-difficulty differences across the 5
instances (members share trajectory seed streams at equal (instance, seed) by
the CRN contract), TOST against the frozen margin [0.8, 1.25] at alpha=0.05.

Writes results/matched/pair_table.csv + docs/matched_analysis.md.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import numpy as np
import pandas as pd
import yaml

from qbound.analysis.matched import tost_equivalence
from qbound.harness.manifest import Manifest
from qbound.measure import instance_difficulty

EPS_GRID = [0.30, 0.15, 0.08, 0.04]
DELTA = 0.10


def instance_difficulties() -> dict[tuple, dict]:
    """(cell_id, instance) -> {eps: {difficulty, censored}} from artifacts."""
    manifest = Manifest(REPO / "results/matched/runs.jsonl")
    records = [r for r in manifest.records().values() if r["status"] == "done"]
    by_instance = defaultdict(list)
    for r in records:
        cfg = r["config"]
        by_instance[(cfg["cell_id"], cfg["instance"])].append(r)
    out = {}
    for key, runs in sorted(by_instance.items()):
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        curves, checkpoints = [], None
        for r in runs:
            p = Path(r["output_path"])
            data = np.load(p if p.is_absolute() else REPO / p)
            curves.append(data["errors"])
            checkpoints = data["checkpoints"]
        out[key] = instance_difficulty(checkpoints, np.vstack(curves), EPS_GRID, DELTA)
    return out


def main() -> None:
    grid = yaml.safe_load((REPO / "configs/grids/matched.yaml").read_text())
    inst = instance_difficulties()
    n_instances = grid["budget"]["instances"]

    rows = []
    for pair in grid["pairs"]:
        pid = pair["pair_id"]
        cell_a, cell_b = f"pair{pid}_k6", f"pair{pid}_k10"
        for eps in EPS_GRID:
            diffs, censored = [], False
            for i in range(n_instances):
                a = inst[(cell_a, i)][eps]
                b = inst[(cell_b, i)][eps]
                censored |= a["censored"] or b["censored"]
                diffs.append(np.log(a["difficulty"]) - np.log(b["difficulty"]))
            tost = tost_equivalence(np.array(diffs))
            rows.append({
                "pair_id": pid,
                "target_t_mix": pair["target_t_mix"],
                "mu_min": pair["mu_min"],
                "eps": eps,
                "ratio_k6_over_k10": tost["ratio"],
                "p_tost": tost["p_tost"],
                "equivalent": tost["equivalent"],
                "any_censored": censored,
            })
            print(f"pair {pid} eps={eps}: ratio={tost['ratio']:.3f} "
                  f"p={tost['p_tost']:.4f} equivalent={tost['equivalent']}", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(REPO / "results/matched/pair_table.csv", index=False)

    n_eq = int(df["equivalent"].sum())
    lines = [
        "# Matched-pair equivalence results (Stage 6, AM-2 design)",
        "",
        f"6 pairs x 4 eps = {len(df)} TOST tests; margin [0.8, 1.25], alpha = 0.05;",
        f"paired over {n_instances} instances with shared trajectory seed streams.",
        "",
        f"**{n_eq}/{len(df)} (pair, eps) combinations declared equivalent.**",
        "",
        "| pair | t_mix target | mu_min | eps | ratio k6/k10 | p_TOST | equivalent |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in df.iterrows():
        lines.append(
            f"| {int(r['pair_id'])} | {r['target_t_mix']:,.0f} | {r['mu_min']:.2e} "
            f"| {r['eps']} | {r['ratio_k6_over_k10']:.3f} | {r['p_tost']:.4f} "
            f"| {'YES' if r['equivalent'] else 'no'} |"
        )
    lines += [
        "",
        "Claim template (frozen prereg): equivalence within the margin supports the",
        "mediators as sufficient statistics for difficulty across degree and local",
        "structure at matched (t_mix, mu_min); non-equivalence quantifies the residual",
        "structural dependence.",
    ]
    (REPO / "docs/matched_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{n_eq}/{len(df)} equivalent -> docs/matched_analysis.md")


if __name__ == "__main__":
    main()
