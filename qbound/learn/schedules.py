"""Step-size schedules (spec 3.2)."""

from __future__ import annotations

import numpy as np


def poly(omega: float = 0.85) -> dict:
    """Exploratory schedule: per-pair polynomial rate alpha(s,a) = 1/n(s,a)^omega."""
    if not 0.5 < omega <= 1.0:
        raise ValueError("omega must be in (0.5, 1] for convergence")
    return {"kind": "poly", "omega": omega}


def theorem_rate(
    t_total: int,
    mu_min: float,
    gamma: float,
    c1: float = 1.0,
    clip: float = 0.5,
) -> dict:
    """Confirmatory schedule: the constant rate of the target theorem
    (arXiv:2102.06548 Theorem 4, eq. 52a — the asynchronous (1-gamma)^4 result):

        eta = c1 * log^3(T) / ((1-gamma) * T * mu_min),   0 < c1 <= 1

    with T the total run length (chosen per target eps by the caller; see
    docs/confirmatory_rate_verification.md for the instantiation decision).
    eta is clipped at `clip`: the theorem presumes T large enough that
    eta << 1, which can fail at loose eps / small T.

    The `verified` flag reflects the sign-off status of the instantiation
    (Option B in the verification document).
    """
    if not 0 < c1 <= 1.0:
        raise ValueError("c1 in (0, 1] per the theorem")
    if t_total < 3:
        raise ValueError("t_total too small")
    eta = c1 * np.log(float(t_total)) ** 3 / ((1.0 - gamma) * t_total * mu_min)
    return {
        "kind": "constant",
        "alpha": float(min(eta, clip)),
        "raw_eta": float(eta),
        "clipped": bool(eta > clip),
        "t_total": int(t_total),
        # Option B instantiation signed off 2026-07-04
        # (docs/confirmatory_rate_verification.md)
        "verified": True,
    }
