"""Quantile-at-T difficulty measure (spec Stage 5).

Per (cell, instance): pool the seed curves; difficulty(eps) = min t such that
the empirical (1-delta)-quantile of error at t is <= eps. delta = 0.1 (frozen):
the 90%-reliable time. Quantile = the ceil((1-delta)*n)-th order statistic
(numpy method='inverted_cdf'): the classical empirical quantile, i.e. at least
90% of seeds have error <= the reported value. Prereg is silent on the
interpolation rule -- decision logged 2026-07-04.

Censoring: if the quantile never crosses eps within the recorded horizon, the
observation is censored at T_cap and enters fits as [T_cap, inf); never dropped.

Bootstrap CIs are taken over instances within a cell (percentile bootstrap,
seeded, deterministic).
"""

from __future__ import annotations

import numpy as np
from numpy.random import SeedSequence

from qbound.seeds import rng_from

DELTA = 0.10


def quantile_curve(errors: np.ndarray, delta: float = DELTA) -> np.ndarray:
    """errors[n_seeds, n_checkpoints] -> (1-delta)-quantile curve[n_checkpoints]."""
    if errors.ndim != 2:
        raise ValueError("errors must be [n_seeds, n_checkpoints]")
    return np.quantile(errors, 1.0 - delta, axis=0, method="inverted_cdf")


def crossing_time(
    checkpoints: np.ndarray, q_curve: np.ndarray, eps: float
) -> tuple[float, bool]:
    """(difficulty, censored): first checkpoint where q_curve <= eps, else (T_last, True)."""
    hit = q_curve <= eps
    if not hit.any():
        return float(checkpoints[-1]), True
    return float(checkpoints[int(np.argmax(hit))]), False


def instance_difficulty(
    checkpoints: np.ndarray,
    errors: np.ndarray,
    eps_grid: list[float],
    delta: float = DELTA,
) -> dict:
    """Difficulty at each eps for one (cell, instance) from its pooled seed curves."""
    q = quantile_curve(errors, delta)
    out = {}
    for eps in eps_grid:
        d, censored = crossing_time(checkpoints, q, eps)
        out[eps] = {"difficulty": d, "censored": censored}
    return out


def cell_difficulty(
    instance_results: list[dict],
    eps_grid: list[float],
    boot_seed: SeedSequence,
    n_boot: int = 2000,
) -> dict:
    """Aggregate instance difficulties -> per-eps median + bootstrap CI over instances.

    instance_results: output dicts of instance_difficulty, one per instance.
    CI is percentile-bootstrap [2.5, 97.5] of the median; censored instances
    propagate a censored flag (any_censored) rather than being dropped.
    """
    rng = rng_from(boot_seed)
    out = {}
    for eps in eps_grid:
        vals = np.array([r[eps]["difficulty"] for r in instance_results])
        cens = np.array([r[eps]["censored"] for r in instance_results])
        n = len(vals)
        idx = rng.integers(0, n, size=(n_boot, n))
        boot_medians = np.median(vals[idx], axis=1)
        out[eps] = {
            "difficulty_median": float(np.median(vals)),
            "ci_lo": float(np.percentile(boot_medians, 2.5)),
            "ci_hi": float(np.percentile(boot_medians, 97.5)),
            "n_instances": n,
            "n_censored": int(cens.sum()),
            "any_censored": bool(cens.any()),
        }
    return out
