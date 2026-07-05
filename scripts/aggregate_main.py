"""Stage 5 aggregation: manifest + artifacts -> results/main/results_main.csv.

One row per (cell, eps): design dials, exact mediators (cell medians), difficulty
(quantile-at-T over pooled seed curves per instance, median over instances),
bootstrap CI, censor accounting. Reads artifacts only; never recomputes runs.

Run after the sweep completes:
    ~/venvs/qbound/bin/python scripts/aggregate_main.py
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

BOOT_DOMAIN = 20260705  # fixed bootstrap seed domain for this aggregation


def main() -> None:
    prereg = yaml.safe_load((REPO / "configs/preregistration.yaml").read_text())
    eps_grid = [float(e) for e in prereg["constants"]["eps_grid"]]
    delta = float(prereg["constants"]["quantile_delta"])

    manifest = Manifest(REPO / "results/main/runs.jsonl")
    records = [r for r in manifest.records().values() if r["status"] == "done"]
    print(f"{len(records)} completed runs in manifest")

    # group seed curves by (cell_id, instance)
    by_instance: dict[tuple, list[dict]] = defaultdict(list)
    for r in records:
        cfg = r["config"]
        by_instance[(cfg["cell_id"], cfg["instance"])].append(r)

    # per-instance difficulty
    inst_results: dict[str, list[dict]] = defaultdict(list)
    inst_censor: dict[str, list[bool]] = defaultdict(list)
    expected = {}
    for (cell_id, instance), runs in sorted(by_instance.items()):
        runs = sorted(runs, key=lambda r: r["config"]["seed"])
        expected[cell_id] = runs[0]["config"]
        curves = []
        checkpoints = None
        for r in runs:
            p = Path(r["output_path"])
            data = np.load(p if p.is_absolute() else REPO / p)
            curves.append(data["errors"])
            checkpoints = data["checkpoints"]
        errors = np.vstack(curves)
        res = instance_difficulty(checkpoints, errors, eps_grid, delta)
        inst_results[cell_id].append(res)
        for eps in eps_grid:
            inst_censor[cell_id].append(res[eps]["censored"])

    med = pd.read_csv(REPO / "results/design/mediators.csv")
    med_cell = med.groupby("cell_id").agg(
        t_mix=("t_mix", "median"), mu_min=("mu_min", "median"),
        spectral_gap=("spectral_gap", "median"),
        t_cover_median=("t_cover_median", "median"),
        family=("family", "first"), tags=("tags", "first"),
        gamma=("gamma", "first"), n_states=("n_states", "first"),
        policy=("policy", "first"),
    )

    rows = []
    for i, (cell_id, instances) in enumerate(sorted(inst_results.items())):
        agg = cell_difficulty(
            instances, eps_grid, SeedSequence([BOOT_DOMAIN, i])
        )
        m = med_cell.loc[cell_id]
        cfg = expected[cell_id]
        n_runs = sum(1 for r in records if r["config"]["cell_id"] == cell_id)
        for eps in eps_grid:
            a = agg[eps]
            rows.append({
                "cell_id": cell_id, "family": m["family"], "tags": m["tags"],
                "policy": m["policy"], "gamma": m["gamma"],
                "n_states": m["n_states"],
                **{f"param_{k}": v for k, v in cfg["params"].items()},
                "t_mix": m["t_mix"], "mu_min": m["mu_min"],
                "spectral_gap": m["spectral_gap"],
                "t_cover": m["t_cover_median"],
                "eps": eps,
                "difficulty": a["difficulty_median"],
                "ci_lo": a["ci_lo"], "ci_hi": a["ci_hi"],
                "n_instances": a["n_instances"],
                "n_censored_instances": a["n_censored"],
                "censored": a["any_censored"],
                "t_cap": cfg["t_cap"], "n_runs": n_runs,
                "frac_converged": frac_converged(
                    [r[eps]["censored"] for r in instances]
                ),
            })

    df = pd.DataFrame(rows)
    dest = REPO / "results/main/results_main.csv"
    df.to_csv(dest, index=False)
    print(f"wrote {dest}: {len(df)} rows ({df['cell_id'].nunique()} cells x {len(eps_grid)} eps)")
    print(f"censored (cell, eps) observations: {int(df['censored'].sum())}")


if __name__ == "__main__":
    main()
