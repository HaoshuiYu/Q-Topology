"""Exact Q* by value iteration on mean rewards (spec 1.6).

Per-(s,a) lazy transition kernel (matches learn/qlearn.py exactly):
    P(s' | s, a) = 1/2 delta(s'=s) + 1/2 delta(s'=neighbor(s,a))

Iterates until ||Q_{i+1} - Q_i||_inf <= 1e-12 (1-gamma) / (2 gamma).
"""

from __future__ import annotations

import numpy as np

from qbound.mdp.build import MDP


def q_star(
    mdp: MDP,
    r_bar: np.ndarray,
    gamma: float,
    tol_scale: float = 1e-12,
    max_iters: int = 1_000_000,
) -> np.ndarray:
    """Q*[n, k_max] float64; NaN at invalid actions."""
    if not 0.0 < gamma < 1.0:
        raise ValueError("gamma must be in (0, 1)")
    valid = mdp.valid
    nb = np.where(valid, mdp.neighbors, 0)  # safe index; masked out below
    r = np.where(valid, r_bar, 0.0)
    tol = tol_scale * (1.0 - gamma) / (2.0 * gamma)

    Q = np.zeros_like(r)
    neg_inf = np.full_like(r, -np.inf)
    for _ in range(max_iters):
        V = np.where(valid, Q, neg_inf).max(axis=1)
        Q_next = r + gamma * (0.5 * V[:, None] + 0.5 * V[nb])
        Q_next = np.where(valid, Q_next, 0.0)
        delta = np.abs(Q_next - Q).max()
        Q = Q_next
        if delta <= tol:
            return np.where(valid, Q, np.nan)
    raise RuntimeError(f"value iteration did not converge in {max_iters} iterations")
