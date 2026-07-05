"""Stage 5 — main sweep (exploratory tier, frozen design).

Runs the full WS block + barbell anchors + skew slice at gamma_base under the
poly(0.85) schedule: every (cell, instance, seed) is one manifest-tracked run.
Per-run sample cap = 3 x raw F1 forecast at the tightest eps (frozen censoring
rule). Resumable and idempotent: completed config hashes are skipped, so the
sweep can be killed and relaunched freely.

Launch DETACHED (long sweeps never run inside an interactive session):
    nohup ~/venvs/qbound/bin/python scripts/run_main_sweep.py >> results/main/sweep.log 2>&1 &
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


def run_one(cfg: dict, artifact_path: str) -> dict:
    """Worker: one learning run. Module-level for pickling."""
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, poly, run_qlearning
    from qbound.seeds import traj_seed

    cell = {
        "cell_id": cfg["cell_id"],
        "family": cfg["family"],
        "params": cfg["params"],
        "policy": cfg["policy"],
        "gamma": cfg["gamma"],
    }
    g, mdp, r_bar = build_cell_instance(cell, cfg["instance"], cfg["master_seed"])
    qs = q_star(mdp, r_bar, cfg["gamma"])
    cps = checkpoint_grid(cfg["t_cap"])
    out = run_qlearning(
        mdp, r_bar, qs, cfg["gamma"], poly(cfg["omega"]), cps,
        traj_seed(cfg["master_seed"], cfg["instance"], cfg["seed"]),
    )
    np.savez_compressed(
        artifact_path,
        checkpoints=out["checkpoints"], errors=out["errors"],
        s0=out["s0"], t_cap=cfg["t_cap"],
    )
    return {"final_error": float(out["errors"][-1])}


def build_configs() -> list[dict]:
    import pandas as pd

    from qbound.harness.grid import enumerate_cells, load_grid
    from qbound.measure.censoring import cell_cap

    grid = load_grid(REPO / "configs/grids/main.yaml")
    cells = enumerate_cells(grid)
    med = pd.read_csv(REPO / "results/design/mediators.csv")
    caps = {}
    for cid, sub in med.groupby("cell_id"):
        caps[cid] = cell_cap(
            float(sub["t_mix"].median()), float(sub["mu_min"].median()),
            float(sub["gamma"].iloc[0]), EPS_TIGHT,
        )
    configs = []
    for cell in cells:
        t_cap = caps[cell["cell_id"]]
        for instance in range(cell["instances"]):
            for seed in range(cell["seeds"]):
                configs.append(
                    {
                        "stage": "main",
                        "cell_id": cell["cell_id"],
                        "family": cell["family"],
                        "params": cell["params"],
                        "policy": cell["policy"],
                        "gamma": cell["gamma"],
                        "instance": instance,
                        "seed": seed,
                        "master_seed": grid["master_seed"],
                        "schedule": "poly",
                        "omega": OMEGA,
                        "t_cap": int(t_cap),
                    }
                )
    return configs


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.manifest import Manifest

    configs = build_configs()
    total_samples = sum(c["t_cap"] for c in configs)
    print(f"main sweep: {len(configs)} runs, worst-case {total_samples:.3e} samples "
          f"(~{total_samples / 3.43e7 / 3600:.0f} core-h at measured throughput)", flush=True)

    manifest = Manifest(REPO / "results/main/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/main/artifacts", WORKERS
    )
    print(f"sweep finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
