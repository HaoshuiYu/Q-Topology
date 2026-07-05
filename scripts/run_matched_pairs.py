"""Stage 6 — matched-pair runs (AM-2 design: WS-vs-WS across k at equal |E|).

Reads configs/grids/matched.yaml (produced by find_matched_pairs.py, ratified
via amendment AM-2). Every (pair member, instance, seed) is one manifest-tracked
run under the poly schedule at gamma_base; trajectory seeds follow the CRN
contract, so members of a pair share noise at equal (instance, seed).

Launch DETACHED via scripts/launch_matched_pairs.sh.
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
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, poly, run_qlearning
    from qbound.seeds import traj_seed

    cell = {
        "cell_id": cfg["cell_id"],
        "family": "ws",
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
    np.savez_compressed(
        artifact_path,
        checkpoints=out["checkpoints"], errors=out["errors"],
        s0=out["s0"], t_cap=cfg["t_cap"],
    )
    return {"final_error": float(out["errors"][-1])}


def build_configs() -> list[dict]:
    import yaml

    from qbound.measure.censoring import cell_cap

    grid = yaml.safe_load((REPO / "configs/grids/matched.yaml").read_text())
    configs = []
    for pair in grid["pairs"]:
        for member_key in ("member_a", "member_b"):
            mem = pair[member_key]
            mu = 1.0 / (mem["n"] * mem["k"])
            t_cap = cell_cap(mem["t_mix"], mu, grid["gamma_base"], EPS_TIGHT)
            cell_id = f"pair{pair['pair_id']}_k{mem['k']}"
            for instance in range(grid["budget"]["instances"]):
                for seed in range(grid["budget"]["seeds"]):
                    configs.append(
                        {
                            "stage": "matched",
                            "pair_id": pair["pair_id"],
                            "cell_id": cell_id,
                            "params": {"n": mem["n"], "k": mem["k"], "p": mem["p"]},
                            "gamma": grid["gamma_base"],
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
    total = sum(c["t_cap"] for c in configs)
    print(f"matched pairs: {len(configs)} runs, worst-case {total:.3e} samples "
          f"(~{total / 3.43e7 / 3600:.0f} core-h)", flush=True)
    manifest = Manifest(REPO / "results/matched/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/matched/artifacts", WORKERS
    )
    print(f"finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
