"""Barbell graphs: the slow-mixing anchor (spec 1.2).

Two cliques K_m joined by a path with L intermediate nodes:

    clique A: nodes 0 .. m-1          (bridge node: 0)
    clique B: nodes m .. 2m-1         (bridge node: m)
    path:     nodes 2m .. 2m+L-1      (A's bridge -- path -- B's bridge)

Total N = 2m + L. L = 0 joins the two bridge nodes directly. Degrees are NOT
near-regular here (clique interiors m-1, bridge nodes m, path nodes 2); mu_min
is computed exactly from pi, never from the 1/(N*k) shortcut.
"""

from __future__ import annotations

from .graph import Graph, graph_from_edges


def barbell_graph(m: int, L: int) -> Graph:
    if m < 3:
        raise ValueError("m must be >= 3 (need cliques, and degree >= 2 everywhere)")
    if L < 0:
        raise ValueError("L must be >= 0")
    n = 2 * m + L
    edges = []
    # clique A on 0..m-1, clique B on m..2m-1
    for base in (0, m):
        for i in range(m):
            for j in range(i + 1, m):
                edges.append((base + i, base + j))
    # path from A's bridge (0) through 2m..2m+L-1 to B's bridge (m)
    chain = [0] + [2 * m + i for i in range(L)] + [m]
    for u, v in zip(chain[:-1], chain[1:]):
        edges.append((min(u, v), max(u, v)))
    return graph_from_edges(
        n, edges, meta={"family": "barbell", "m": m, "L": L, "n": n}
    )
