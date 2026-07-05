"""Stage 8 — gamma subgrid runs (spec Stage 8 + amendment A1).

BEFORE launching (spec requirement), reruns the forecast for every (cell, gamma)
at the tightest eps, applies the 20x-median single-cell budget cap check, and
applies the pre-registered trim rule: the barbell x 0.85 cell is dropped if it
alone exceeds 25% of the remaining core-hour budget. The recheck is written to
docs/gamma_forecast.md at launch.

Q* is recomputed per gamma inside each run (cheap). Runtime censoring cap per
(cell, gamma) = 3 x raw F1 forecast (frozen rule; AM-1).
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

EPS_TIGHT = 0.04
OMEGA = 0.85
WORKERS = 14
UPS = 34_296_878          # measured, docs/microbenchmark.md
BUDGET_CORE_H = 4000.0    # frozen (D4)
SPENT_CORE_H = 60.0       # main + pilot + matched, generous estimate
TRIM_FRACTION = 0.25      # pre-registered trim rule


def run_one(cfg: dict, artifact_path: str) -> dict:
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, poly, run_qlearning
    from qbound.seeds import traj_seed

    cell = {
        "cell_id": cfg["cell_id"],
        "family": cfg["family"],
        "params": cfg["params"],
        "policy": {"kind": "uniform"},
        "gamma": cfg["gamma"],
    }
    g, mdp, r_bar = build_cell_instance(cell, cfg["instance"], cfg["master_seed"])
    qs = q_star(mdp, r_bar, cfg["gamma"])
    out = run_qlearning(
        mdp, r_bar, qs, cfg["gamma"], poly(cfg["omega"]),
        checkpoint_grid(cfg["t_cap"]),
        traj_seed(cfg["master_seed"], cfg["instance"], cfg["seed"]),
    )
    np.savez_compressed(artifact_path, checkpoints=out["checkpoints"],
                        errors=out["errors"], s0=out["s0"], t_cap=cfg["t_cap"])
    return {"final_error": float(out["errors"][-1])}


def build_configs_with_recheck() -> list[dict]:
    import pandas as pd
    import yaml

    from qbound.measure.censoring import cell_cap

    grid = yaml.safe_load((REPO / "configs/grids/gamma.yaml").read_text())
    med = pd.read_csv(REPO / "results/design/mediators.csv")
    med_cell = med.groupby("cell_id").agg(t_mix=("t_mix", "median"),
                                          mu_min=("mu_min", "median"))
    budget = grid["budget"]
    n_runs = budget["instances"] * budget["seeds"]

    lines = ["# Stage 8 pre-launch forecast recheck", "",
             f"Measured throughput {UPS:,} up/s; budget {BUDGET_CORE_H:,.0f} core-h, "
             f"~{SPENT_CORE_H:,.0f} spent; trim rule: barbell x 0.85 dropped if it "
             f"alone exceeds {TRIM_FRACTION:.0%} of the remainder.", "",
             "| cell | gamma | t_cap/run | cell core-h |", "|---|---|---|---|"]
    configs, total_core_h = [], 0.0
    remaining = BUDGET_CORE_H - SPENT_CORE_H
    for cell in grid["cells"]:
        cid = cell["cell_id"]
        m = med_cell.loc[cid]
        for gamma in grid["gammas"]:
            t_cap = cell_cap(float(m["t_mix"]), float(m["mu_min"]), gamma, EPS_TIGHT)
            cell_core_h = t_cap * n_runs / UPS / 3600.0
            drop = (cid.startswith("barbell") and gamma == 0.85
                    and cell_core_h > TRIM_FRACTION * remaining)
            lines.append(f"| {cid} | {gamma} | {t_cap:.3e} | {cell_core_h:,.1f}"
                         f"{' DROPPED (trim rule)' if drop else ''} |")
            if drop:
                continue
            total_core_h += cell_core_h
            params = ({"n": cell["n"], "k": cell["k"], "p": cell["p"]}
                      if cell["family"] == "ws" else {"m": cell["m"], "L": cell["L"]})
            for instance in range(budget["instances"]):
                for seed in range(budget["seeds"]):
                    configs.append({
                        "stage": "gamma", "cell_id": cid, "family": cell["family"],
                        "params": params, "gamma": gamma, "instance": instance,
                        "seed": seed, "master_seed": grid["master_seed"],
                        "schedule": "poly", "omega": OMEGA, "t_cap": int(t_cap),
                    })
    lines += ["", f"Total worst-case: {total_core_h:,.0f} core-h "
                  f"({total_core_h / remaining:.0%} of remaining budget); "
                  f"{len(configs)} runs."]
    (REPO / "docs/gamma_forecast.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-3:]), flush=True)
    if total_core_h > remaining:
        raise RuntimeError("gamma subgrid exceeds remaining budget; do not launch")
    return configs


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.manifest import Manifest

    configs = build_configs_with_recheck()
    manifest = Manifest(REPO / "results/gamma/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/gamma/artifacts", WORKERS
    )
    print(f"finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
