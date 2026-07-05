"""Descriptive graph/chain metrics (spec 1.6): spectral gap, diameter,
clustering, degree stats, and simulated cover time on the exact kernel.
"""

from __future__ import annotations

import numpy as np
from numba import njit
from numpy.random import SeedSequence
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path

from qbound.graphs.graph import Graph
from qbound.mdp.build import MDP
from qbound.seeds import integer_seed

_SYMMETRY_TOL = 1e-10


def spectral_gap(P: np.ndarray, pi: np.ndarray) -> tuple[float, bool]:
    """(1 - lambda_2, reversible_flag).

    Reversible chains (uniform policy on an undirected graph) are symmetrized
    via the similarity transform S = D^{1/2} P D^{-1/2}, D = diag(pi), and
    eigvalsh is used. Non-reversible chains (e.g. skewed policy) fall back to
    the modulus of the second-largest eigenvalue of P.
    """
    sqrt_pi = np.sqrt(pi)
    S = (sqrt_pi[:, None] * P) / sqrt_pi[None, :]
    asym = np.abs(S - S.T).max()
    if asym < _SYMMETRY_TOL:
        lam = np.linalg.eigvalsh(0.5 * (S + S.T))
        return float(1.0 - lam[-2]), True
    lam = np.abs(np.linalg.eigvals(P))
    lam.sort()
    return float(1.0 - lam[-2]), False


def diameter(graph: Graph) -> int:
    rows, cols = [], []
    for i, nb in enumerate(graph.neighbors):
        rows.extend([i] * len(nb))
        cols.extend(nb.tolist())
    adj = csr_matrix(
        (np.ones(len(rows)), (rows, cols)), shape=(graph.n, graph.n)
    )
    d = shortest_path(adj, method="D", unweighted=True, directed=False)
    return int(d.max())


def avg_clustering(graph: Graph) -> float:
    """Mean local clustering coefficient (nodes with degree < 2 contribute 0)."""
    neighbor_sets = [set(nb.tolist()) for nb in graph.neighbors]
    coeffs = np.zeros(graph.n)
    for i, nb in enumerate(graph.neighbors):
        d = len(nb)
        if d < 2:
            continue
        links = 0
        nb_list = nb.tolist()
        for x in range(d):
            sx = neighbor_sets[nb_list[x]]
            for y in range(x + 1, d):
                if nb_list[y] in sx:
                    links += 1
        coeffs[i] = 2.0 * links / (d * (d - 1))
    return float(coeffs.mean())


def degree_stats(graph: Graph) -> dict:
    deg = graph.degrees
    return {
        "deg_min": int(deg.min()),
        "deg_max": int(deg.max()),
        "deg_mean": float(deg.mean()),
    }


@njit(cache=True)
def _cover_walks(cum_P, starts, seed, step_cap):
    """Sequential cover-time walks on the kernel given by row-wise CDFs cum_P."""
    np.random.seed(seed)
    n = cum_P.shape[0]
    n_walks = starts.shape[0]
    times = np.empty(n_walks, dtype=np.int64)
    for w in range(n_walks):
        visited = np.zeros(n, dtype=np.bool_)
        s = starts[w]
        visited[s] = True
        remaining = n - 1
        t = 0
        while remaining > 0 and t < step_cap:
            u = np.random.random()
            s = np.searchsorted(cum_P[s], u)
            if s >= n:  # numerical edge: u beyond last cdf entry
                s = n - 1
            t += 1
            if not visited[s]:
                visited[s] = True
                remaining -= 1
        times[w] = t if remaining == 0 else -1  # -1 marks a capped walk
    return times


def cover_time(
    mdp: MDP,
    seed_seq: SeedSequence,
    n_walks: int = 200,
    step_cap: int = 200_000_000,
) -> dict:
    """Median cover time over n_walks simulated walks on the exact lazy kernel.

    Start states are drawn uniformly at random (recorded); capped walks are
    reported via frac_capped and excluded from the median only if some walks
    finished. No closed form exists for t_cover -- simulation on the known
    kernel is the pre-registered estimator (spec 0.1, F3).
    """
    from qbound.seeds import rng_from

    rng = rng_from(seed_seq)
    starts = rng.integers(0, mdp.n_states, size=n_walks).astype(np.int64)
    kernel_seed = integer_seed(seed_seq) % (2**32)
    cum_P = np.cumsum(mdp.P_lazy, axis=1)
    times = _cover_walks(cum_P, starts, kernel_seed, step_cap)
    finished = times[times >= 0]
    return {
        "t_cover_median": float(np.median(finished)) if len(finished) else float("inf"),
        "frac_capped": float((times < 0).mean()),
        "n_walks": n_walks,
    }
