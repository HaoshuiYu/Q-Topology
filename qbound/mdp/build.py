"""MDP assembly (spec 1.3).

States = nodes; actions = sorted neighbor list (action j -> j-th smallest
neighbor, deterministic). Laziness (spec 3.1 design decision): a coin flip on
the TRANSITION OUTCOME -- with probability 1/2 the agent stays regardless of
action. Hence per-(s,a) kernel

    P(s' | s, a) = 1/2 * delta(s'=s) + 1/2 * delta(s'=neighbor(s,a))

and the policy-induced state kernel is P_lazy = 1/2 I + 1/2 P_walk, where
P_walk[s, s'] = sum_a beta(a|s) [neighbor(s,a) = s']. The trajectory the
learner experiences IS the chain whose t_mix / mu_min are computed here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from qbound.graphs.graph import Graph


@dataclass(frozen=True)
class MDP:
    graph: Graph
    beta: np.ndarray        # [n, k_max] policy over action indices, 0 at invalid
    neighbors: np.ndarray   # [n, k_max] int64, -1 padding
    valid: np.ndarray       # [n, k_max] bool
    degrees: np.ndarray     # [n] int64
    P_lazy: np.ndarray      # [n, n] float64 dense

    @property
    def n_states(self) -> int:
        return self.graph.n


def build_mdp(graph: Graph, beta: np.ndarray) -> MDP:
    neighbors, valid = graph.padded_neighbors()
    n = graph.n
    if beta.shape != neighbors.shape:
        raise ValueError(f"beta shape {beta.shape} != {neighbors.shape}")
    row_sums = beta.sum(axis=1)
    if not np.allclose(row_sums, 1.0, atol=1e-13):
        raise ValueError("beta rows must sum to 1")
    if (beta[~valid] != 0).any():
        raise ValueError("beta must be 0 at invalid actions")

    P_walk = np.zeros((n, n), dtype=np.float64)
    rows = np.repeat(np.arange(n), neighbors.shape[1])[valid.ravel()]
    cols = neighbors[valid]
    np.add.at(P_walk, (rows, cols), beta[valid])

    P_lazy = 0.5 * np.eye(n) + 0.5 * P_walk
    return MDP(
        graph=graph,
        beta=beta,
        neighbors=neighbors,
        valid=valid,
        degrees=graph.degrees,
        P_lazy=P_lazy,
    )
