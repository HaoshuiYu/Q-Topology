"""Stage 7.2 escalation B' (see the addendum in confirmatory_rate_verification.md).

Per (cell, eps): rerun the 30-seed constant-rate batch at T_j = 3 x forecast x 4^j,
j = 1..4, stopping at the first j whose 90%-quantile crosses eps. eta follows the
theorem's (52a) at each T_j. Batches run in ascending j so early crossings stop
the ladder; completed hashes are skipped on resume.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from scripts.run_confirmatory import CORNERS, CROSSOVER_EPS, EPS_TIERS, SEEDS, run_one

WORKERS = 14
MAX_J = 4


def batch_configs(cid, params, gamma, master_seed, mu_min, t_cap):
    from qbound.learn.schedules import theorem_rate

    rate = theorem_rate(int(t_cap), mu_min, gamma)
    return [
        {
            "stage": "confirmatory_b2", "cell_id": cid, "params": params,
            "gamma": gamma, "target_eps": None, "instance": 0, "seed": seed,
            "master_seed": master_seed, "schedule": "theorem_constant",
            "alpha": rate["alpha"], "t_cap": int(t_cap),
        }
        for seed in range(SEEDS)
    ]


def batch_crossed(manifest_records, configs, eps) -> bool:
    import numpy as np

    from qbound.harness.manifest import config_hash
    from qbound.measure import crossing_time, quantile_curve

    curves, checkpoints = [], None
    for cfg in sorted(configs, key=lambda c: c["seed"]):
        rec = manifest_records[config_hash(cfg)]
        p = Path(rec["output_path"])
        data = np.load(p if p.is_absolute() else REPO / p)
        curves.append(data["errors"])
        checkpoints = data["checkpoints"]
    q = quantile_curve(np.vstack(curves))
    _, censored = crossing_time(checkpoints, q, eps)
    return not censored


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    import pandas as pd

    from qbound.harness.executor import run_pending_parallel
    from qbound.harness.grid import enumerate_cells, load_grid
    from qbound.harness.manifest import Manifest
    from qbound.measure.censoring import cell_cap

    grid = load_grid(REPO / "configs/grids/main.yaml")
    cells = {c["cell_id"]: c for c in enumerate_cells(grid)}
    med = pd.read_csv(REPO / "results/design/mediators.csv")
    med_cell = med.groupby("cell_id").agg(t_mix=("t_mix", "median"),
                                          mu_min=("mu_min", "median"))
    gamma = grid["gamma_base"]

    import numpy as np

    t_star = 1.0 / ((1.0 - gamma) ** 3 * CROSSOVER_EPS**2)
    ws = med_cell.loc[[c for c in med_cell.index if c.startswith("ws_")]]
    nearest = (np.log(ws["t_mix"]) - np.log(t_star)).abs().idxmin()
    chosen = CORNERS + [nearest]

    manifest = Manifest(REPO / "results/confirmatory/runs.jsonl")
    t0 = time.time()
    summary = []
    for cid in chosen:
        m = med_cell.loc[cid]
        for eps in EPS_TIERS:
            base_cap = cell_cap(float(m["t_mix"]), float(m["mu_min"]), gamma, eps)
            crossed_at = None
            for j in range(1, MAX_J + 1):
                t_cap = int(base_cap * 4**j)
                configs = batch_configs(cid, cells[cid]["params"], gamma,
                                        grid["master_seed"], float(m["mu_min"]), t_cap)
                print(f"{cid} eps={eps} j={j}: T={t_cap:.2e}", flush=True)
                run_pending_parallel(manifest, configs, run_one,
                                     REPO / "results/confirmatory/artifacts", WORKERS)
                if batch_crossed(manifest.records(), configs, eps):
                    crossed_at = j
                    print(f"  crossed at j={j}", flush=True)
                    break
            summary.append((cid, eps, crossed_at))
    print(f"done in {(time.time() - t0) / 3600:.2f} h wall", flush=True)
    for cid, eps, j in summary:
        print(f"summary {cid} eps={eps}: first crossing at j={j}", flush=True)


if __name__ == "__main__":
    main()
