"""Quick Stage 2 pre-probe: how far can barbell anchors and the pure ring
extend the t_mix ceiling? Informs the crossover verdict and Gate A tuning.
Not part of the registered design; exploratory instrumentation only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from numpy.random import SeedSequence

from qbound.exact import mixing_time, occupancy, stationary_distribution
from qbound.graphs import barbell_graph, ws_graph
from qbound.mdp import build_mdp, uniform_policy


def report(label, mdp):
    pi = stationary_distribution(mdp.P_lazy)
    tm = mixing_time(mdp.P_lazy, pi)
    _, mu = occupancy(pi, mdp.beta, mdp.valid)
    print(f"{label}: t_mix={tm:,} mu_min={mu:.2e}", flush=True)


if __name__ == "__main__":
    for m, L in [(16, 10), (20, 14), (25, 20)]:
        g = barbell_graph(m, L)
        report(f"barbell m={m} L={L} (N={g.n})", build_mdp(g, uniform_policy(g)))

    g = ws_graph(1000, 6, 0.0, SeedSequence(1))
    report("pure ring N=1000 k=6 (p=0)", build_mdp(g, uniform_policy(g)))
