"""Stage 7.2 — confirmatory tier under the target theorem's constant rate.

5 cells (4 corners of the mediator cloud + the nearest-to-crossover cell) x
eps in {0.15, 0.04} x 30 seeds; one independent batch per (cell, eps) -- no
threshold reuse. Rate: theorem_rate (arXiv:2102.06548 eq. 52a) instantiated
per docs/confirmatory_rate_verification.md Option B: T = 3 x F1 forecast at
the target eps, c1 = 1, clip 0.5.

Refuses to launch without --signed-off, which asserts the verification
document's sign-off box has been checked.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

EPS_TIERS = [0.15, 0.04]
SEEDS = 30
WORKERS = 14
CORNERS = ["ws_N200_k10_p1.0", "ws_N200_k6_p0.0",
           "ws_N1000_k10_p1.0", "ws_N1000_k6_p0.0"]
CROSSOVER_EPS = 0.08  # nearest-to-crossover selection reference (gamma_base)


def run_one(cfg: dict, artifact_path: str) -> dict:
    import numpy as np

    from qbound.exact import q_star
    from qbound.harness.grid import build_cell_instance
    from qbound.learn import checkpoint_grid, run_qlearning
    from qbound.seeds import traj_seed

    cell = {"cell_id": cfg["cell_id"], "family": "ws", "params": cfg["params"],
            "policy": {"kind": "uniform"}, "gamma": cfg["gamma"]}
    g, mdp, r_bar = build_cell_instance(cell, cfg["instance"], cfg["master_seed"])
    qs = q_star(mdp, r_bar, cfg["gamma"])
    out = run_qlearning(
        mdp, r_bar, qs, cfg["gamma"],
        {"kind": "constant", "alpha": cfg["alpha"]},
        checkpoint_grid(cfg["t_cap"]),
        traj_seed(cfg["master_seed"], cfg["instance"], cfg["seed"]),
    )
    np.savez_compressed(artifact_path, checkpoints=out["checkpoints"],
                        errors=out["errors"], s0=out["s0"], t_cap=cfg["t_cap"])
    return {"final_error": float(out["errors"][-1])}


def build_configs() -> list[dict]:
    import pandas as pd
    import yaml

    from qbound.harness.grid import enumerate_cells, load_grid
    from qbound.learn.schedules import theorem_rate
    from qbound.measure.censoring import cell_cap

    grid = load_grid(REPO / "configs/grids/main.yaml")
    cells = {c["cell_id"]: c for c in enumerate_cells(grid)}
    med = pd.read_csv(REPO / "results/design/mediators.csv")
    med_cell = med.groupby("cell_id").agg(t_mix=("t_mix", "median"),
                                          mu_min=("mu_min", "median"))
    gamma = grid["gamma_base"]

    # nearest-to-crossover: t_mix closest to t_mix* = 1/((1-g)^3 eps^2) in log space
    import numpy as np

    t_star = 1.0 / ((1.0 - gamma) ** 3 * CROSSOVER_EPS**2)
    ws = med_cell.loc[[c for c in med_cell.index if c.startswith("ws_")]]
    nearest = (np.log(ws["t_mix"]) - np.log(t_star)).abs().idxmin()
    chosen = CORNERS + [nearest]
    print(f"confirmatory cells: {chosen} (crossover ref t*={t_star:,.0f})", flush=True)

    configs = []
    for cid in chosen:
        m = med_cell.loc[cid]
        for eps in EPS_TIERS:
            t_cap = cell_cap(float(m["t_mix"]), float(m["mu_min"]), gamma, eps)
            rate = theorem_rate(t_cap, float(m["mu_min"]), gamma)
            print(f"  {cid} eps={eps}: T={t_cap:.2e} eta={rate['alpha']:.4f}"
                  f"{' (clipped)' if rate['clipped'] else ''}", flush=True)
            for seed in range(SEEDS):
                configs.append({
                    "stage": "confirmatory", "cell_id": cid,
                    "params": cells[cid]["params"], "gamma": gamma,
                    "target_eps": eps, "instance": 0, "seed": seed,
                    "master_seed": grid["master_seed"],
                    "schedule": "theorem_constant", "alpha": rate["alpha"],
                    "t_cap": int(t_cap),
                })
    return configs


def main() -> None:
    if "--signed-off" not in sys.argv:
        raise SystemExit(
            "refusing to launch: the rate instantiation requires sign-off "
            "(docs/confirmatory_rate_verification.md); rerun with --signed-off"
        )
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.manifest import Manifest

    configs = build_configs()
    total = sum(c["t_cap"] for c in configs)
    print(f"confirmatory tier: {len(configs)} runs, {total:.2e} samples "
          f"(~{total / 3.43e7 / 3600:.1f} core-h)", flush=True)
    manifest = Manifest(REPO / "results/confirmatory/runs.jsonl")
    t0 = time.time()
    counts = run_pending_parallel(
        manifest, configs, run_one, REPO / "results/confirmatory/artifacts", WORKERS
    )
    print(f"finished in {(time.time() - t0) / 3600:.2f} h wall: {counts}", flush=True)


if __name__ == "__main__":
    main()
