"""Stage 3 throughput microbenchmark (spec 3.3 acceptance + spec 2.3 forecast input).

Measures single-core updates/sec of the numba Q-learning kernel on a
representative main-grid cell (N=500, k=10). Result feeds the Gate A forecast
(replacing the assumed 5e6 updates/sec) and is recorded in docs/microbenchmark.md.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from numpy.random import SeedSequence

from qbound.exact import q_star
from qbound.graphs import ws_graph
from qbound.learn import checkpoint_grid, poly, run_qlearning
from qbound.mdp import build_mdp, reward_means, uniform_policy
from qbound.seeds import reward_seed, traj_seed

TARGET = 5e6  # prereg throughput target (updates/sec/core)


def main() -> None:
    g = ws_graph(500, 10, 0.05, SeedSequence(123))
    mdp = build_mdp(g, uniform_policy(g))
    r_bar = reward_means(g.n, g.k_max, mdp.valid, reward_seed(1, 0))
    qs = q_star(mdp, r_bar, 0.6)

    # warm-up: JIT compile
    run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85),
                  checkpoint_grid(100_000), traj_seed(1, 0, 0))

    T = 50_000_000
    cps = checkpoint_grid(T)
    t0 = time.perf_counter()
    run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85), cps, traj_seed(1, 0, 1))
    dt = time.perf_counter() - t0
    ups = T / dt

    verdict = "PASS" if ups >= TARGET else "FAIL"
    report = (
        "# Throughput microbenchmark (Stage 3)\n\n"
        f"- cell: WS N=500, k=10, p=0.05; poly(0.85); gamma=0.6; T={T:,}\n"
        f"- wall time: {dt:.2f} s (single core, incl. {len(cps)} checkpoints)\n"
        f"- **throughput: {ups:,.0f} updates/sec/core**\n"
        f"- prereg target >= {TARGET:,.0f}: **{verdict}**\n"
    )
    dest = REPO / "docs" / "microbenchmark.md"
    dest.write_text(report, encoding="utf-8")
    print(report)
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
