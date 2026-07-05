"""Stage 8 aggregation: gamma-sweep artifacts -> results/gamma/results_gamma.csv.

Same procedure as aggregate_main.py (quantile-at-T per instance, median +
bootstrap CI over instances, censor accounting), one row per (cell, gamma, eps).
Mediators (t_mix, mu_min, t_cover) are gamma-independent and joined from the
Stage 2 survey. Run after the gamma sweep completes.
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

from qbound.harness.manifest import Manifest
from qbound.measure import cell_difficulty, frac_converged, instance_difficulty
from qbound.seeds import SeedSequence

BOOT_DOMAIN = 20260707


def main() -> None:
    prereg = yaml.safe_load((REPO / "configs/preregistration.yaml").read_text())
    eps_grid = [float(e) for e in prereg["constants"]["eps_grid"]]
    delta = float(prereg["constants"]["quantile_delta"])

    manifest = Manifest(REPO / "results/gamma/runs.jsonl")
    records = [r for r in manifest.records().values() if r["status"] == "done"]
    print(f"{len(records)} completed runs in manifest")

    by_instance = defaultdict(list)
    for r in records:
        cfg = r["config"]
        by_instance[(cfg["cell_id"], cfg["gamma"], cfg["instance"])].append(r)

    inst_results = defaultdict(list)
    t_caps = {}
    for (cell_id, gamma, _instance), runs in sorted(by_instance.items()):
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        curves, checkpoints = [], None
        for r in runs:
            p = Path(r["output_path"])
            data = np.load(p if p.is_absolute() else REPO / p)
            curves.append(data["errors"])
            checkpoints = data["checkpoints"]
        res = instance_difficulty(checkpoints, np.vstack(curves), eps_grid, delta)
        inst_results[(cell_id, gamma)].append(res)
        t_caps[(cell_id, gamma)] = runs[0]["config"]["t_cap"]

    med = pd.read_csv(REPO / "results/design/mediators.csv")
    med_cell = med.groupby("cell_id").agg(
        t_mix=("t_mix", "median"), mu_min=("mu_min", "median"),
        t_cover=("t_cover_median", "median"), family=("family", "first"),
        n_states=("n_states", "first"),
    )

    rows = []
    for i, ((cell_id, gamma), instances) in enumerate(sorted(inst_results.items())):
        agg = cell_difficulty(instances, eps_grid, SeedSequence([BOOT_DOMAIN, i]))
        m = med_cell.loc[cell_id]
        for eps in eps_grid:
            a = agg[eps]
            rows.append({
                "cell_id": cell_id, "family": m["family"],
                "n_states": m["n_states"], "gamma": gamma,
                "t_mix": m["t_mix"], "mu_min": m["mu_min"], "t_cover": m["t_cover"],
                "eps": eps,
                "difficulty": a["difficulty_median"],
                "ci_lo": a["ci_lo"], "ci_hi": a["ci_hi"],
                "n_instances": a["n_instances"],
                "n_censored_instances": a["n_censored"],
                "censored": a["any_censored"],
                "t_cap": t_caps[(cell_id, gamma)],
                "frac_converged": frac_converged(
                    [r[eps]["censored"] for r in instances]
                ),
            })
    df = pd.DataFrame(rows)
    dest = REPO / "results/gamma/results_gamma.csv"
    df.to_csv(dest, index=False)
    print(f"wrote {dest}: {len(df)} rows; censored: {int(df['censored'].sum())}")


if __name__ == "__main__":
    main()
