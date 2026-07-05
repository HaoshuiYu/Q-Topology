"""Profile-likelihood CI for the horizon exponent theta (amendment A1).

theta is profiled: for each grid value, all other parameters are re-optimized
(fit_form with fix_theta) and the profile NLL recorded. The 95% CI is the set
{theta : 2 * (NLL(theta) - min NLL) <= chi2_{1, 0.95} = 3.841}.

The registered claim template permits EXCLUSION statements only: "the data
exclude theta <= a at 95%; consistent with b." Point claims are forbidden.
"""

from __future__ import annotations

import numpy as np

CHI2_95_DF1 = 3.841


def profile_theta(
    X: dict,
    difficulty: np.ndarray,
    censored: np.ndarray | None = None,
    form_name: str = "F1",
    theta_grid: np.ndarray | None = None,
) -> dict:
    from .fits import fit_form

    if theta_grid is None:
        theta_grid = np.arange(0.0, 8.01, 0.1)
    nll = np.array([
        fit_form(form_name, X, difficulty, censored, fix_theta=float(t))["nll"]
        for t in theta_grid
    ])
    nll_min = float(nll.min())
    inside = 2.0 * (nll - nll_min) <= CHI2_95_DF1
    ci = theta_grid[inside]
    return {
        "form": form_name,
        "theta_grid": theta_grid.tolist(),
        "profile_nll": nll.tolist(),
        "theta_hat": float(theta_grid[int(nll.argmin())]),
        "ci_lo": float(ci.min()),
        "ci_hi": float(ci.max()),
        "ci_open_below": bool(inside[0]),
        "ci_open_above": bool(inside[-1]),
    }


def exclusion_statement(profile: dict) -> str:
    """Mandatory phrasing per the frozen claim template."""
    lo, hi = profile["ci_lo"], profile["ci_hi"]
    parts = []
    if not profile["ci_open_below"]:
        parts.append(f"the data exclude theta <= {lo - 0.1:.1f} at 95%")
    if not profile["ci_open_above"]:
        parts.append(f"and theta >= {hi + 0.1:.1f}")
    if not parts:
        return "the data do not constrain theta within the searched range"
    return f"{' '.join(parts)}; consistent with values in [{lo:.1f}, {hi:.1f}]"
