"""EXPLORATORY extension: skew sweep for a mu_min exponent with a CI.

The registered slice had one skew level (q = 0.02, one cell) -- enough to
reject table-size-only scaling, not enough for an exponent estimate. This
sweep varies the starvation level q over {0.20, 0.10, 0.05, 0.02, 0.01} on
3 graph instances of the same base cell (N=500, k=10, p=0.05; N*k fixed),
recomputing mu_min EXACTLY per (instance, q) from pi under the skewed policy.
Same difficulty statistic, same seed hierarchy (trajectory seeds shared with
the main sweep at equal (instance, seed): paired). NOT part of the frozen
design; labeled exploratory everywhere it is reported.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

Q_LEVELS = [0.20, 0.10, 0.05, 0.02, 0.01]
INSTANCES = 9   # raised from 3 so the instance-bootstrap CI has support
SEEDS = 30
WORKERS = 14
EPS_TIGHT = 0.04
BASE = {"n": 500, "k": 10, "p": 0.05}
GAMMA = 0.6
MASTER = 20260702


def run_one(cfg: dict, artifact_path: str) -> dict:
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, poly, run_qlearning
    from qbound.seeds import traj_seed

    cell = {"cell_id": cfg["cell_id"], "family": "ws", "params": cfg["params"],
            "policy": cfg["policy"], "gamma": cfg["gamma"]}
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


def build_configs() -> list[dict]:
    """Exact mu_min per (instance, q) sets each cap; mediators recomputed here."""
    from qbound.exact import mixing_time, occupancy, stationary_distribution
    from qbound.harness.grid import build_cell_instance
    from qbound.measure.censoring import cell_cap

    configs = []
    for q in Q_LEVELS:
        cell = {"cell_id": f"skewsweep_q{q}", "family": "ws", "params": dict(BASE),
                "policy": {"kind": "skewed", "q": q}, "gamma": GAMMA}
        for instance in range(INSTANCES):
            g, mdp, _ = build_cell_instance(cell, instance, MASTER)
            pi = stationary_distribution(mdp.P_lazy)
            t_mix = mixing_time(mdp.P_lazy, pi)
            _, mu_min = occupancy(pi, mdp.beta, mdp.valid)
            t_cap = cell_cap(t_mix, mu_min, GAMMA, EPS_TIGHT)
            print(f"q={q} inst={instance}: mu_min={mu_min:.3e} t_mix={t_mix:,} "
                  f"t_cap={t_cap:.2e}", flush=True)
            for seed in range(SEEDS):
                configs.append({
                    "stage": "skew_sweep", "cell_id": cell["cell_id"],
                    "params": dict(BASE), "policy": {"kind": "skewed", "q": q},
                    "gamma": GAMMA, "instance": instance, "seed": seed,
                    "master_seed": MASTER, "schedule": "poly", "omega": 0.85,
                    "t_cap": int(t_cap), "mu_min_exact": mu_min, "t_mix": t_mix,
                })
    return configs


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.manifest import Manifest

    configs = build_configs()
    total = sum(c["t_cap"] for c in configs)
    print(f"skew sweep: {len(configs)} runs, {total:.2e} samples "
          f"(~{total / 3.43e7 / 3600:.0f} core-h)", flush=True)
    manifest = Manifest(REPO / "results/skew/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/skew/artifacts", WORKERS
    )
    print(f"finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
