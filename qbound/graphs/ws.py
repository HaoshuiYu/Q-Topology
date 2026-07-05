"""Watts–Strogatz-style near-regular graphs via degree-preserving randomization.

Spec 1.1: start from a ring lattice (N, k even) and perform
``s = round(p * |E| * 10)`` ACCEPTED double-edge swaps:

    sample edges (a,b), (c,d)  ->  rewire to (a,d), (c,b)

A proposal is rejected (and does not count toward s) if it would create a
self-loop or a multi-edge. Degrees stay exactly k for every node -- this
deliberately replaces classic WS rewiring so that mu_min = 1/(N*k) exactly
under the uniform policy. Disconnected results are rejected and the whole
construction is retried with a fresh child seed.
"""

from __future__ import annotations

from numpy.random import SeedSequence

from qbound.seeds import rng_from
from .graph import Graph, graph_from_edges, is_connected

# Hard ceiling on proposals per accepted swap before declaring the attempt stuck.
_MAX_PROPOSAL_FACTOR = 200


def ring_lattice_edges(n: int, k: int) -> list[tuple[int, int]]:
    """Ring lattice: node i adjacent to i +/- 1 .. k/2 (mod n)."""
    if k % 2 != 0:
        raise ValueError("k must be even")
    if k >= n:
        raise ValueError("k must be < n")
    edges = []
    half = k // 2
    for i in range(n):
        for off in range(1, half + 1):
            j = (i + off) % n
            edges.append((min(i, j), max(i, j)))
    return edges


def ring_lattice(n: int, k: int) -> Graph:
    return graph_from_edges(
        n, ring_lattice_edges(n, k), meta={"family": "ring", "n": n, "k": k}
    )


def ws_graph(
    n: int,
    k: int,
    p: float,
    seed_seq: SeedSequence,
    max_retries: int = 50,
) -> Graph:
    """Degree-preserving randomized ring lattice, disorder parameter p in [0, 1]."""
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be in [0, 1]")
    children = seed_seq.spawn(max_retries)
    for attempt, child in enumerate(children):
        edge_set = _randomize(n, k, p, child)
        if edge_set is not None and is_connected(n, edge_set):
            g = graph_from_edges(
                n,
                edge_set,
                meta={"family": "ws", "n": n, "k": k, "p": p, "attempt": attempt},
            )
            assert (g.degrees == k).all(), "degree preservation violated"
            return g
    raise RuntimeError(
        f"ws_graph(n={n}, k={k}, p={p}): no connected graph in {max_retries} attempts"
    )


def _randomize(n: int, k: int, p: float, child_seed: SeedSequence):
    """One randomization attempt; returns an edge set or None if stuck."""
    rng = rng_from(child_seed)
    edges = ring_lattice_edges(n, k)
    edge_set = set(edges)
    target = round(p * len(edges) * 10)
    accepted = 0
    proposals = 0
    max_proposals = _MAX_PROPOSAL_FACTOR * max(target, 1)
    while accepted < target:
        proposals += 1
        if proposals > max_proposals:
            return None
        i, j = rng.integers(0, len(edges), size=2)
        if i == j:
            continue
        a, b = edges[i]
        c, d = edges[j]
        # random orientation of each edge
        if rng.integers(0, 2):
            a, b = b, a
        if rng.integers(0, 2):
            c, d = d, c
        # require 4 distinct endpoints (excludes self-loops and shared-node degeneracies)
        if len({a, b, c, d}) < 4:
            continue
        e1 = (min(a, d), max(a, d))
        e2 = (min(c, b), max(c, b))
        if e1 in edge_set or e2 in edge_set:
            continue
        edge_set.discard(edges[i])
        edge_set.discard(edges[j])
        edge_set.add(e1)
        edge_set.add(e2)
        edges[i] = e1
        edges[j] = e2
        accepted += 1
    return edge_set
