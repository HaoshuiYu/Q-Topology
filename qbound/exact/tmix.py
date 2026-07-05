"""Worst-case total-variation mixing time (spec 1.6).

t_mix = min{ t : max_s TV(P^t(s, .), pi) <= 1/4 }.

Strategy: repeated squaring (doubling) to bracket t_mix, then integer bisection
where P^t for arbitrary t is assembled from the cached binary powers. Worst-case
TV distance to stationarity is non-increasing in t, so bisection is valid.

Memory note: caches ~log2(t_mix) dense [n, n] matrices. For the planned grid
(WS n <= 1000, barbell n <= a few hundred) this is well under 1 GB.
"""

from __future__ import annotations

import numpy as np

DEFAULT_THRESHOLD = 0.25
_MAX_DOUBLINGS = 60


def worst_case_tv(M: np.ndarray, pi: np.ndarray) -> float:
    """max_s TV(M[s, :], pi) for a row-stochastic matrix M."""
    return float(0.5 * np.abs(M - pi[None, :]).sum(axis=1).max())


def mixing_time(
    P: np.ndarray,
    pi: np.ndarray,
    threshold: float = DEFAULT_THRESHOLD,
) -> int:
    """Exact worst-case TV mixing time via doubling + bisection."""
    if worst_case_tv(P, pi) <= threshold:
        return 1
    # powers[j] = P^(2^j)
    powers = [P]
    while worst_case_tv(powers[-1], pi) > threshold:
        if len(powers) > _MAX_DOUBLINGS:
            raise RuntimeError("mixing_time: exceeded doubling cap (2^60 steps)")
        powers.append(powers[-1] @ powers[-1])
    lo = 1 << (len(powers) - 2)   # d(lo) > threshold
    hi = 1 << (len(powers) - 1)   # d(hi) <= threshold
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if worst_case_tv(_matrix_power(powers, mid), pi) <= threshold:
            hi = mid
        else:
            lo = mid
    return hi


def _matrix_power(powers: list[np.ndarray], t: int) -> np.ndarray:
    """P^t from cached binary powers powers[j] = P^(2^j)."""
    result = None
    bit = 0
    while (1 << bit) <= t:
        if t & (1 << bit):
            result = powers[bit] if result is None else result @ powers[bit]
        bit += 1
    return result


def mixing_time_bruteforce(
    P: np.ndarray,
    pi: np.ndarray,
    threshold: float = DEFAULT_THRESHOLD,
    t_cap: int = 10_000_000,
) -> int:
    """Reference implementation: step M <- M P one t at a time. Test use only."""
    M = P.copy()
    t = 1
    while worst_case_tv(M, pi) > threshold:
        M = M @ P
        t += 1
        if t > t_cap:
            raise RuntimeError("mixing_time_bruteforce: exceeded t_cap")
    return t
