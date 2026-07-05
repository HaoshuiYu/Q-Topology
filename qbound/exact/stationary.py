"""Exact stationary distribution and state-action occupancy (spec 1.6).

pi solves pi P = pi. Computed by a dense linear solve (replace one balance
equation with the normalization constraint) followed by iterative refinement
until the L1 residual meets the 1e-12 contract; a hard assert enforces it.
"""

from __future__ import annotations

import numpy as np
import scipy.linalg

RESIDUAL_TOL = 1e-12
_REFINE_STEPS = 5


def stationary_distribution(P: np.ndarray) -> np.ndarray:
    """Stationary distribution of a row-stochastic irreducible kernel P."""
    n = P.shape[0]
    # Solve A x = b where A is (P^T - I) with the last row replaced by ones.
    A = P.T - np.eye(n)
    A[-1, :] = 1.0
    b = np.zeros(n)
    b[-1] = 1.0
    lu, piv = scipy.linalg.lu_factor(A)
    pi = scipy.linalg.lu_solve((lu, piv), b)
    # Iterative refinement drives the residual toward machine precision.
    for _ in range(_REFINE_STEPS):
        if _residual_l1(pi, P) <= RESIDUAL_TOL / 10:
            break
        r = b - A @ pi
        pi = pi + scipy.linalg.lu_solve((lu, piv), r)
    pi = pi / pi.sum()
    res = _residual_l1(pi, P)
    assert res < RESIDUAL_TOL, f"stationary residual {res:.3e} >= {RESIDUAL_TOL}"
    assert (pi > 0).all(), "stationary distribution has non-positive entries"
    return pi


def _residual_l1(pi: np.ndarray, P: np.ndarray) -> float:
    return float(np.abs(pi @ P - pi).sum())


def occupancy(pi: np.ndarray, beta: np.ndarray, valid: np.ndarray):
    """State-action occupancy mu(s,a) = pi(s) * beta(a|s); returns (mu, mu_min).

    mu is NaN at invalid actions; mu_min is the minimum over valid pairs.
    """
    mu = pi[:, None] * beta
    mu = np.where(valid, mu, np.nan)
    mu_min = float(np.nanmin(mu))
    return mu, mu_min
