"""Candidate functional forms F0-F3 (frozen prereg 0.1, amendment A1).

Each form maps exact mediators + (gamma, eps) to predicted difficulty. Per A1
the horizon exponent theta is a FREE parameter in every form's main term.
Positive constants are parameterized in log space; theta is free-bounded.

Rows are dicts/arrays with columns: t_mix, mu_min, t_cover, gamma, eps.
"""

from __future__ import annotations

import numpy as np

THETA_BOUNDS = (0.0, 8.0)


def _main_term(logA, theta, mu_min, gamma, eps):
    return np.exp(logA) / (mu_min * (1.0 - gamma) ** theta * eps**2)


def f0_predict(params, X):
    logA, theta = params
    return _main_term(logA, theta, X["mu_min"], X["gamma"], X["eps"])


def f1_predict(params, X):
    logA, logB, theta = params
    main = _main_term(logA, theta, X["mu_min"], X["gamma"], X["eps"])
    burn = np.exp(logB) * X["t_mix"] / (X["mu_min"] * (1.0 - X["gamma"]))
    return main + burn


def f2_predict(params, X):
    logA, theta2 = params
    return np.exp(logA) * X["t_mix"] / ((1.0 - X["gamma"]) ** theta2 * X["eps"] ** 2)


def f3_predict(params, X):
    logA, logC, theta = params
    cover = np.exp(logA) * X["t_cover"] / (1.0 - X["gamma"])
    main = _main_term(logC, theta, X["mu_min"], X["gamma"], X["eps"])
    return cover + main


FORMS = {
    "F0": {"predict": f0_predict, "n_params": 2, "x0": [0.0, 4.0]},
    "F1": {"predict": f1_predict, "n_params": 3, "x0": [0.0, 0.0, 4.0]},
    "F2": {"predict": f2_predict, "n_params": 2, "x0": [0.0, 2.0]},
    "F3": {"predict": f3_predict, "n_params": 3, "x0": [0.0, 0.0, 4.0]},
}


def burn_in_share(params, X) -> np.ndarray:
    """F1's fitted burn-in fraction of predicted difficulty (the money figure)."""
    logA, logB, theta = params
    main = _main_term(logA, theta, X["mu_min"], X["gamma"], X["eps"])
    burn = np.exp(logB) * X["t_mix"] / (X["mu_min"] * (1.0 - X["gamma"]))
    return burn / (main + burn)
