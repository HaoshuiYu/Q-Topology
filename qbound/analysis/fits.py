"""Form fitting (spec Stage 9.1-9.2).

Nonlinear least squares on log D jointly across the eps-grid (shared constants
within each form -- this is what distinguishes the forms), generalized to a
censored Gaussian likelihood: censored observations (D >= T_cap) contribute
the log survival probability instead of a squared residual; never dropped.

The noise scale sigma (on log D) is a jointly-fit nuisance parameter.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

from .forms import FORMS


def _nll(theta_vec, predict, X, log_d, censored):
    *params, log_sigma = theta_vec
    sigma = np.exp(log_sigma)
    pred = np.log(np.maximum(predict(params, X), 1e-300))
    z = (log_d - pred) / sigma
    obs = ~censored
    nll = np.sum(0.5 * z[obs] ** 2 + np.log(sigma))
    if censored.any():
        # P(D > T_cap) under the log-normal model, floored for stability
        surv = norm.sf(z[censored])
        nll += -np.sum(np.log(np.maximum(surv, 1e-12)))
    return nll


def fit_form(form_name: str, X: dict, difficulty: np.ndarray,
             censored: np.ndarray | None = None,
             fix_theta: float | None = None) -> dict:
    """Fit one form; X is a dict of column arrays; returns params + AIC/BIC.

    fix_theta: pin the horizon exponent (always the form's LAST parameter).
    Required when the data contain a single gamma: A and theta are then
    confounded (only A/(1-gamma)^theta is identified), so theta is fixed at 4
    per the pre-registered fallback until gamma-sweep rows exist (A1/A2).
    """
    form = FORMS[form_name]
    predict = form["predict"]
    base_x0 = list(form["x0"])
    n_free = form["n_params"]
    if fix_theta is None and len(np.unique(X["gamma"])) < 2:
        raise ValueError(
            "single-gamma data cannot identify theta; pass fix_theta (prereg fallback: 4)"
        )
    if fix_theta is not None:
        base_predict = predict
        predict = lambda params, X: base_predict(list(params) + [fix_theta], X)  # noqa: E731
        base_x0 = base_x0[:-1]
        n_free -= 1
    n = len(difficulty)
    censored = np.zeros(n, dtype=bool) if censored is None else censored
    log_d = np.log(difficulty)
    x0 = np.array(base_x0 + [np.log(0.5)])

    best = None
    # multi-start: scale offsets guard against the log-constant local minima
    for offset in (0.0, -3.0, 3.0, -6.0):
        start = x0.copy()
        start[0] += offset
        res = minimize(
            _nll, start, args=(predict, X, log_d, censored),
            method="Nelder-Mead",
            options={"maxiter": 20000, "xatol": 1e-8, "fatol": 1e-10},
        )
        if best is None or res.fun < best.fun:
            best = res
    k = n_free + 1  # + sigma
    fitted = best.x[:-1].tolist()
    if fix_theta is not None:
        fitted = fitted + [fix_theta]
    return {
        "form": form_name,
        "params": fitted,
        "theta_fixed": fix_theta is not None,
        "sigma": float(np.exp(best.x[-1])),
        "nll": float(best.fun),
        "aic": float(2 * k + 2 * best.fun),
        "bic": float(k * np.log(n) + 2 * best.fun),
        "n_obs": n,
        "n_censored": int(censored.sum()),
        "converged": bool(best.success),
    }


def lr_test_f0_vs_f1(fit0: dict, fit1: dict) -> dict:
    """Likelihood-ratio test for B > 0 (F0 nested in F1 at B = 0, boundary).

    The boundary null makes the LR statistic a 50:50 mixture of chi2_0 and
    chi2_1; the reported p halves the chi2_1 tail accordingly.
    """
    from scipy.stats import chi2

    lr = 2.0 * (fit0["nll"] - fit1["nll"])
    lr = max(lr, 0.0)
    p = 0.5 * chi2.sf(lr, df=1)
    return {"lr_statistic": float(lr), "p_value": float(p)}
