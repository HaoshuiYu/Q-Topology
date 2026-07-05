"""Stage 1 acceptance tests: exact layer (spec 'Acceptance tests (Stage 1)')."""

import numpy as np
import pytest
from numpy.random import SeedSequence

from qbound.exact import (
    mixing_time,
    mixing_time_bruteforce,
    occupancy,
    q_star,
    stationary_distribution,
)
from qbound.exact.metrics import spectral_gap
from qbound.graphs import barbell_graph, ws_graph
from qbound.graphs.graph import graph_from_edges
from qbound.mdp import build_mdp, uniform_policy


@pytest.fixture(scope="module")
def ws_mdp():
    g = ws_graph(100, 6, 0.05, SeedSequence(3))
    return build_mdp(g, uniform_policy(g))


def test_ws_uniform_stationary(ws_mdp):
    """Regular WS + uniform policy -> pi uniform to 1e-12; mu_min == 1/(N*k)."""
    pi = stationary_distribution(ws_mdp.P_lazy)
    n, k = 100, 6
    assert np.abs(pi - 1.0 / n).max() < 1e-12
    _, mu_min = occupancy(pi, ws_mdp.beta, ws_mdp.valid)
    assert abs(mu_min - 1.0 / (n * k)) < 1e-12


def test_detailed_balance_ws(ws_mdp):
    """Reversibility: pi_i P_ij = pi_j P_ji on WS."""
    pi = stationary_distribution(ws_mdp.P_lazy)
    F = pi[:, None] * ws_mdp.P_lazy
    assert np.abs(F - F.T).max() < 1e-12


def test_barbell_stationary_degree_proportional():
    """Uniform policy on any undirected graph: pi proportional to degree."""
    g = barbell_graph(6, 4)
    mdp = build_mdp(g, uniform_policy(g))
    pi = stationary_distribution(mdp.P_lazy)
    deg = g.degrees.astype(float)
    assert np.abs(pi - deg / deg.sum()).max() < 1e-12


def test_tmix_sandwich(ws_mdp):
    """(1/gap - 1) ln 2 <= t_mix <= ln(4/pi_min)/gap for the lazy chain."""
    pi = stationary_distribution(ws_mdp.P_lazy)
    t_mix = mixing_time(ws_mdp.P_lazy, pi)
    gap, reversible = spectral_gap(ws_mdp.P_lazy, pi)
    assert reversible
    lower = (1.0 / gap - 1.0) * np.log(2.0)
    upper = np.log(4.0 / pi.min()) / gap
    assert lower <= t_mix <= upper


def test_tmix_ring_matches_bruteforce():
    """p=0 ring at N=50: doubling+bisection within 20% of brute-force reference."""
    g = ws_graph(50, 2, 0.0, SeedSequence(0))
    mdp = build_mdp(g, uniform_policy(g))
    pi = stationary_distribution(mdp.P_lazy)
    t_ref = mixing_time_bruteforce(mdp.P_lazy, pi)
    t_fast = mixing_time(mdp.P_lazy, pi)
    assert abs(t_fast - t_ref) <= 0.2 * t_ref
    # the ring reference itself scales as Theta(N^2): sanity-band the constant
    assert 0.02 * 50**2 <= t_ref <= 5 * 50**2


def test_value_iteration_triangle_closed_form():
    """3-state hand-solvable MDP (triangle, reward 1 at node 0 only).

    With the lazy kernel P(s'|s,a) = 1/2 stay + 1/2 move:
        V0 = (1 - g/2)/(1 - g),  V1 = V2 = (g/2)/(1 - g)
        Q*(0, .) = V0;  Q*(1, ->0) = V1;  Q*(1, ->2) = g * V1  (sym. for node 2)
    """
    gamma = 0.6
    g = graph_from_edges(3, [(0, 1), (1, 2), (0, 2)])
    mdp = build_mdp(g, uniform_policy(g))
    r_bar = np.array([[1.0, 1.0], [0.0, 0.0], [0.0, 0.0]])
    Q = q_star(mdp, r_bar, gamma)

    v1 = (gamma / 2) / (1 - gamma)
    v0 = 1 + v1
    # node 0 neighbors sorted [1, 2]; node 1: [0, 2]; node 2: [0, 1]
    expect = np.array([[v0, v0], [v1, gamma * v1], [v1, gamma * v1]])
    assert np.abs(Q - expect).max() < 1e-9


def test_value_iteration_constant_reward():
    """Constant reward c -> Q* = c/(1-gamma) everywhere."""
    gamma, c = 0.85, 0.7
    g = ws_graph(30, 4, 0.2, SeedSequence(5))
    mdp = build_mdp(g, uniform_policy(g))
    r_bar = np.where(mdp.valid, c, np.nan)
    Q = q_star(mdp, r_bar, gamma)
    assert np.nanmax(np.abs(Q - c / (1 - gamma))) < 1e-9
