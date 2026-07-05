"""Stage 1 acceptance tests: graph constructors."""

import numpy as np
import pytest
from numpy.random import SeedSequence

from qbound.graphs import barbell_graph, ring_lattice, ws_graph
from qbound.graphs.graph import is_connected


def test_ring_lattice_structure():
    g = ring_lattice(10, 4)
    assert g.n == 10
    assert (g.degrees == 4).all()
    # node 0 adjacent to 1, 2, 8, 9
    assert g.neighbors[0].tolist() == [1, 2, 8, 9]


@pytest.mark.parametrize("n,k,p", [(100, 6, 0.05), (200, 10, 0.2), (100, 6, 1.0)])
def test_ws_degrees_exactly_k(n, k, p):
    g = ws_graph(n, k, p, SeedSequence(42))
    assert (g.degrees == k).all()
    # no self-loops / multi-edges by construction; check sorted unique neighbors
    for i, nb in enumerate(g.neighbors):
        assert i not in nb
        assert len(np.unique(nb)) == k


def test_ws_p0_is_ring():
    g = ws_graph(50, 6, 0.0, SeedSequence(1))
    ring = ring_lattice(50, 6)
    for a, b in zip(g.neighbors, ring.neighbors):
        assert (a == b).all()


def test_ws_deterministic():
    g1 = ws_graph(100, 6, 0.2, SeedSequence(7))
    g2 = ws_graph(100, 6, 0.2, SeedSequence(7))
    for a, b in zip(g1.neighbors, g2.neighbors):
        assert (a == b).all()


def test_ws_seed_sensitivity():
    g1 = ws_graph(100, 6, 0.2, SeedSequence(7))
    g2 = ws_graph(100, 6, 0.2, SeedSequence(8))
    assert any((a != b).any() for a, b in zip(g1.neighbors, g2.neighbors))


def test_ws_connected():
    for seed in range(5):
        g = ws_graph(100, 6, 1.0, SeedSequence(seed))
        edge_set = {
            (min(i, int(j)), max(i, int(j)))
            for i, nb in enumerate(g.neighbors)
            for j in nb
        }
        assert is_connected(g.n, edge_set)


def test_barbell_structure():
    m, L = 5, 3
    g = barbell_graph(m, L)
    assert g.n == 2 * m + L
    deg = g.degrees
    # bridge nodes 0 and m have degree m; other clique nodes m-1; path nodes 2
    assert deg[0] == m and deg[m] == m
    assert all(deg[i] == m - 1 for i in range(1, m))
    assert all(deg[i] == m - 1 for i in range(m + 1, 2 * m))
    assert all(deg[i] == 2 for i in range(2 * m, 2 * m + L))


def test_barbell_L0_direct_join():
    g = barbell_graph(4, 0)
    assert g.n == 8
    assert 4 in g.neighbors[0]
