"""Step-size schedules (spec 3.2)."""

from __future__ import annotations


def poly(omega: float = 0.85) -> dict:
    """Exploratory schedule: per-pair polynomial rate alpha(s,a) = 1/n(s,a)^omega."""
    if not 0.5 < omega <= 1.0:
        raise ValueError("omega must be in (0.5, 1] for convergence")
    return {"kind": "poly", "omega": omega}


def constant_from_theorem(
    eps: float,
    t_mix: float,
    mu_min: float,
    gamma: float,
    c1: float = 1.0,
    c2: float = 1.0,
) -> dict:
    """Confirmatory schedule: constant rate as prescribed by the target theorem
    (Li et al. 2021, asynchronous Q-learning refinement), computed per target eps.

    TODO: verify this formula and the constants c1, c2 against the paper's
    theorem statement BEFORE the confirmatory tier runs. Placeholder structure:

        alpha = c1 * min( (1-gamma)^4 * eps^2 , c2 / t_mix )

    following the theorem's constant-rate scaling; c1/c2 are config parameters
    so a correction is a config change, not a code change. The verified flag
    stays False until the check against the paper is done.
    """
    if not 0 < eps < 1:
        raise ValueError("eps in (0,1)")
    alpha = c1 * min((1.0 - gamma) ** 4 * eps**2, c2 / t_mix)
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"theorem rate alpha={alpha} outside (0,1); check inputs")
    return {"kind": "constant", "alpha": alpha, "eps": eps, "verified": False}
