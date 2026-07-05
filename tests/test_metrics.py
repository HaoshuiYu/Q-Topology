"""Metrics sanity tests (kept tiny: numba JIT compile happens here)."""

import numpy as np
from numpy.random import SeedSequence

from qbound.exact.metrics import avg_clustering, cover_time, diameter, spectral_gap
from qbound.exact.stationary import stationary_distribution
from qbound.graphs import ring_lattice, ws_graph
from qbound.graphs.graph import graph_from_edges
from qbound.mdp import build_mdp, uniform_policy
from qbound.seeds import cover_seed


def test_diameter_ring():
    g = ring_lattice(10, 2)
    assert diameter(g) == 5


def test_clustering_triangle_vs_ring():
    tri = graph_from_edges(3, [(0, 1), (1, 2), (0, 2)])
    assert abs(avg_clustering(tri) - 1.0) < 1e-12
    cyc = ring_lattice(10, 2)
    assert avg_clustering(cyc) == 0.0


def test_spectral_gap_reversible_ws():
    g = ws_graph(60, 4, 0.2, SeedSequence(11))
    mdp = build_mdp(g, uniform_policy(g))
    pi = stationary_distribution(mdp.P_lazy)
    gap, reversible = spectral_gap(mdp.P_lazy, pi)
    assert reversible
    assert 0.0 < gap < 1.0


def test_cover_time_small_graph():
    g = ring_lattice(12, 4)
    mdp = build_mdp(g, uniform_policy(g))
    out = cover_time(mdp, cover_seed(0, 0), n_walks=50, step_cap=1_000_000)
    assert out["frac_capped"] == 0.0
    # coupon-collector floor: need at least n-1 moves, laziness doubles it roughly
    assert out["t_cover_median"] > 12
    # determinism
    out2 = cover_time(mdp, cover_seed(0, 0), n_walks=50, step_cap=1_000_000)
    assert out2["t_cover_median"] == out["t_cover_median"]
