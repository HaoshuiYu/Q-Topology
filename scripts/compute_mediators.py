"""Stage 2.2: exact mediators for every cell x instance of the design grid.

Writes results/design/mediators.csv (one row per cell x instance) with the
exact quantities the forms consume: t_mix, mu_min, spectral gap, t_cover,
plus descriptive stats. Pure exact-layer computation -- no learning runs.

Usage:
    python scripts/compute_mediators.py [--grid configs/grids/main.yaml] [--workers 8]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def _one_instance(job):
    cell, instance_index, master_seed = job
    from qbound.exact import mixing_time, occupancy, stationary_distribution
    from qbound.exact.metrics import (
        avg_clustering,
        cover_time,
        degree_stats,
        diameter,
        spectral_gap,
    )
    from qbound.harness.grid import build_cell_instance
    from qbound.seeds import cover_seed

    g, mdp, _ = build_cell_instance(cell, instance_index, master_seed)
    pi = stationary_distribution(mdp.P_lazy)
    t_mix = mixing_time(mdp.P_lazy, pi)
    _, mu_min = occupancy(pi, mdp.beta, mdp.valid)
    gap, reversible = spectral_gap(mdp.P_lazy, pi)
    cover = cover_time(mdp, cover_seed(master_seed, instance_index))
    row = {
        "cell_id": cell["cell_id"],
        "family": cell["family"],
        "tags": "|".join(cell["tags"]),
        "gamma": cell["gamma"],
        "instance": instance_index,
        "n_states": g.n,
        "policy": cell["policy"]["kind"],
        "policy_q": cell["policy"].get("q", ""),
        "t_mix": t_mix,
        "mu_min": mu_min,
        "spectral_gap": gap,
        "reversible": reversible,
        "t_cover_median": cover["t_cover_median"],
        "cover_frac_capped": cover["frac_capped"],
        "diameter": diameter(g),
        "avg_clustering": avg_clustering(g),
        "instances_budget": cell["instances"],
        "seeds_budget": cell["seeds"],
        **{f"param_{k}": v for k, v in cell["params"].items()},
        **degree_stats(g),
    }
    print(f"done {cell['cell_id']} inst={instance_index} t_mix={t_mix:,}", flush=True)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default="configs/grids/main.yaml")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="results/design/mediators.csv")
    args = ap.parse_args()

    os.environ.setdefault("OMP_NUM_THREADS", "2")
    from qbound.harness.grid import enumerate_cells, load_grid

    grid = load_grid(REPO / args.grid)
    cells = enumerate_cells(grid)
    master_seed = grid["master_seed"]
    jobs = [
        (cell, i, master_seed) for cell in cells for i in range(cell["instances"])
    ]
    print(f"{len(cells)} cells, {len(jobs)} instances", flush=True)

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(_one_instance, jobs))

    dest = REPO / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({k for r in rows for k in r}, key=lambda x: (x != "cell_id", x))
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {dest} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
