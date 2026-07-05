"""Behavior policies (spec 1.4).

A policy is a row-stochastic array beta[n, k_max] over ACTION INDICES
(action j = j-th smallest neighbor); entries at invalid actions are 0.
The policy is part of the exact kernel computation: t_mix, pi, mu_min are
all properties of the policy-induced lazy chain.
"""

from __future__ import annotations

import numpy as np

from qbound.graphs.graph import Graph


def uniform_policy(graph: Graph) -> np.ndarray:
    """beta(a|s) = 1/deg(s) on valid actions."""
    _, valid = graph.padded_neighbors()
    deg = graph.degrees.astype(np.float64)
    beta = np.where(valid, 1.0 / deg[:, None], 0.0)
    return beta


def skewed_policy(graph: Graph, q: float) -> np.ndarray:
    """One designated action per state (action 0, the smallest-numbered neighbor)
    gets probability q; the remaining deg-1 actions split 1-q uniformly.

    q < 1/deg starves the designated action -> drives mu_min down while leaving
    the topology (and roughly t_mix) alone. Requires deg >= 2 everywhere.
    """
    if not 0.0 < q < 1.0:
        raise ValueError("q must be in (0, 1)")
    _, valid = graph.padded_neighbors()
    deg = graph.degrees
    if (deg < 2).any():
        raise ValueError("skewed policy requires degree >= 2 at every node")
    beta = np.where(valid, ((1.0 - q) / (deg - 1).astype(np.float64))[:, None], 0.0)
    beta[:, 0] = q
    return beta
