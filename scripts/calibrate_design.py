"""Stage 2 design calibration (spec 2.1: "tune p levels to spread log t_mix
roughly evenly -- iterate here, it's free").

Probes a ladder of disorder levels p at every planned (N, k), and a ladder of
barbell (m, L) sizes, computing exact t_mix / mu_min for one instance each.
Output feeds the choice of p levels and barbell anchors in
configs/grids/main.yaml; the chosen design is then ratified (or not) at
GATE A on the full 5-instance mediator pass.

Exploratory instrumentation only -- not part of the registered design.
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

P_LADDER = [0.0, 0.0002, 0.0005, 0.001, 0.002, 0.005, 0.01, 0.05, 0.2, 1.0]
NK_GRID = [(200, 6), (200, 10), (500, 6), (500, 10), (1000, 6), (1000, 10)]
BARBELL_LADDER = [(25, 20), (30, 30), (35, 40), (40, 50), (50, 60), (60, 80)]
PROBE_SEED = 20260702


def _probe_ws(args):
    n, k, p = args
    from numpy.random import SeedSequence

    from qbound.exact import mixing_time, occupancy, stationary_distribution
    from qbound.graphs import ws_graph
    from qbound.mdp import build_mdp, uniform_policy

    g = ws_graph(n, k, p, SeedSequence([PROBE_SEED, n, k, int(p * 1e6)]))
    mdp = build_mdp(g, uniform_policy(g))
    pi = stationary_distribution(mdp.P_lazy)
    tm = mixing_time(mdp.P_lazy, pi)
    _, mu = occupancy(pi, mdp.beta, mdp.valid)
    return ("ws", n, k, p, tm, mu)


def _probe_barbell(args):
    m, L = args
    from qbound.exact import mixing_time, occupancy, stationary_distribution
    from qbound.graphs import barbell_graph
    from qbound.mdp import build_mdp, uniform_policy

    g = barbell_graph(m, L)
    mdp = build_mdp(g, uniform_policy(g))
    pi = stationary_distribution(mdp.P_lazy)
    tm = mixing_time(mdp.P_lazy, pi)
    _, mu = occupancy(pi, mdp.beta, mdp.valid)
    return ("barbell", m, L, None, tm, mu)


def main() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    ws_jobs = [(n, k, p) for n, k in NK_GRID for p in P_LADDER]
    with ProcessPoolExecutor(max_workers=8) as pool:
        ws_rows = list(pool.map(_probe_ws, ws_jobs))
        bb_rows = list(pool.map(_probe_barbell, BARBELL_LADDER))

    lines = [
        "# Design calibration probe (Stage 2, exploratory)",
        "",
        "One instance per point; uniform policy; lazy kernel; exact quantities.",
        "",
        "## WS p-ladder",
        "",
        "| N | k | p | t_mix | mu_min |",
        "|---|---|---|---|---|",
    ]
    for _, n, k, p, tm, mu in ws_rows:
        lines.append(f"| {n} | {k} | {p} | {tm:,} | {mu:.3e} |")
        print(f"ws N={n} k={k} p={p}: t_mix={tm:,} mu_min={mu:.3e}", flush=True)
    lines += ["", "## Barbell ladder", "", "| m | L | N | t_mix | mu_min |", "|---|---|---|---|---|"]
    for _, m, L, _p, tm, mu in bb_rows:
        lines.append(f"| {m} | {L} | {2*m+L} | {tm:,} | {mu:.3e} |")
        print(f"barbell m={m} L={L}: t_mix={tm:,} mu_min={mu:.3e}", flush=True)

    dest = REPO / "docs" / "design_calibration.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
