"""Shared undirected-graph container used by every constructor.

States are nodes; the action set of a node is its SORTED neighbor list
(action j -> j-th smallest neighbor), so the MDP layer is deterministic
given the graph (spec 1.3).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class Graph:
    """Immutable undirected graph.

    Attributes
    ----------
    n : number of nodes.
    neighbors : object array of length n; ``neighbors[i]`` is a sorted int64
        array of the neighbors of node i.
    meta : constructor provenance (family, parameters, seed info).
    """

    n: int
    neighbors: tuple
    meta: dict = field(default_factory=dict)

    @property
    def degrees(self) -> np.ndarray:
        return np.array([len(nb) for nb in self.neighbors], dtype=np.int64)

    @property
    def k_max(self) -> int:
        return int(self.degrees.max())

    @property
    def n_edges(self) -> int:
        return int(self.degrees.sum()) // 2

    def padded_neighbors(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (neighbors[n, k_max] padded with -1, valid mask[n, k_max])."""
        k_max = self.k_max
        out = np.full((self.n, k_max), -1, dtype=np.int64)
        valid = np.zeros((self.n, k_max), dtype=bool)
        for i, nb in enumerate(self.neighbors):
            out[i, : len(nb)] = nb
            valid[i, : len(nb)] = True
        return out, valid


def graph_from_edges(n: int, edges, meta: dict | None = None) -> Graph:
    """Build a Graph from an iterable of undirected edges (u, v)."""
    adj = [[] for _ in range(n)]
    for u, v in edges:
        if u == v:
            raise ValueError(f"self-loop at node {u}")
        adj[u].append(v)
        adj[v].append(u)
    neighbors = []
    for i, lst in enumerate(adj):
        arr = np.array(sorted(lst), dtype=np.int64)
        if len(np.unique(arr)) != len(arr):
            raise ValueError(f"multi-edge at node {i}")
        neighbors.append(arr)
    return Graph(n=n, neighbors=tuple(neighbors), meta=meta or {})


def is_connected(n: int, edge_set: set[tuple[int, int]]) -> bool:
    """BFS connectivity check on an edge set of canonical (min, max) tuples."""
    if n == 0:
        return True
    adj = [[] for _ in range(n)]
    for u, v in edge_set:
        adj[u].append(v)
        adj[v].append(u)
    seen = np.zeros(n, dtype=bool)
    stack = [0]
    seen[0] = True
    count = 1
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if not seen[v]:
                seen[v] = True
                count += 1
                stack.append(v)
    return count == n
