"""Design grid enumeration (spec 2.1).

Reads configs/grids/*.yaml and expands it into a flat list of CELLS. A cell is
one experimental condition: (family, structural params, policy, gamma) plus its
instance/seed budget. Instances within a cell differ only by instance_index
(-> graph_seed, reward_seed); trajectories differ by seed_index (-> traj_seed).
"""

from __future__ import annotations

from pathlib import Path

import yaml


def load_grid(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def enumerate_cells(grid: dict) -> list[dict]:
    """Expand a grid config into cell dicts with stable cell_ids."""
    cells: list[dict] = []

    ws = grid.get("ws_block")
    if ws:
        for n in ws["N"]:
            for k in ws["k"]:
                for p in ws["p"]:
                    cells.append(
                        {
                            "cell_id": f"ws_N{n}_k{k}_p{p}",
                            "family": "ws",
                            "params": {"n": n, "k": k, "p": float(p)},
                            "policy": {"kind": "uniform"},
                            "gamma": grid["gamma_base"],
                            "instances": ws["instances"],
                            "seeds": ws["seeds"],
                            "tags": ["main"],
                        }
                    )

    bb = grid.get("barbell_anchors")
    if bb:
        for cfg in bb["configs"]:
            m, L = cfg["m"], cfg["L"]
            cells.append(
                {
                    "cell_id": f"barbell_m{m}_L{L}",
                    "family": "barbell",
                    "params": {"m": m, "L": L},
                    "policy": {"kind": "uniform"},
                    "gamma": grid["gamma_base"],
                    "instances": bb["instances"],
                    "seeds": bb["seeds"],
                    "tags": ["anchor"],
                }
            )

    sk = grid.get("skew_slice")
    if sk:
        base = sk["cell"]
        for q in sk["q"]:
            policy = (
                {"kind": "uniform"}
                if q == "uniform"
                else {"kind": "skewed", "q": float(q)}
            )
            qtag = "uniform" if q == "uniform" else f"q{q}"
            cells.append(
                {
                    "cell_id": f"skew_N{base['N']}_k{base['k']}_p{base['p']}_{qtag}",
                    "family": "ws",
                    "params": {"n": base["N"], "k": base["k"], "p": float(base["p"])},
                    "policy": policy,
                    "gamma": grid["gamma_base"],
                    "instances": sk["instances"],
                    "seeds": sk["seeds"],
                    "tags": ["skew"],
                }
            )

    ids = [c["cell_id"] for c in cells]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate cell_ids in grid expansion")
    return cells


def build_cell_instance(cell: dict, instance_index: int, master_seed: int):
    """Materialize (graph, mdp, r_bar) for one instance of a cell."""
    from qbound.graphs import barbell_graph, ws_graph
    from qbound.mdp import build_mdp, reward_means, skewed_policy, uniform_policy
    from qbound.seeds import graph_seed, reward_seed

    params = cell["params"]
    if cell["family"] == "ws":
        g = ws_graph(
            params["n"], params["k"], params["p"],
            graph_seed(master_seed, instance_index),
        )
    elif cell["family"] == "barbell":
        g = barbell_graph(params["m"], params["L"])
    else:
        raise ValueError(f"unknown family {cell['family']}")

    pol = cell["policy"]
    beta = (
        uniform_policy(g) if pol["kind"] == "uniform" else skewed_policy(g, pol["q"])
    )
    mdp = build_mdp(g, beta)
    r_bar = reward_means(
        g.n, g.k_max, mdp.valid, reward_seed(master_seed, instance_index)
    )
    return g, mdp, r_bar
