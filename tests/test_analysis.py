"""Stage 9 tests: forms, censored fits, LR test, holdout -- on synthetic data
with KNOWN ground truth, so recovery is checkable exactly."""

import numpy as np
from numpy.random import SeedSequence

from qbound.analysis.fits import fit_form, lr_test_f0_vs_f1
from qbound.analysis.forms import FORMS, burn_in_share, f1_predict
from qbound.analysis.holdout import holdout_comparison
from qbound.seeds import rng_from

TRUE = [np.log(0.02), np.log(0.5), 4.0]  # A=0.02, B=0.5, theta=4


def synthetic(n_cells=30, noise=0.10, seed=0):
    """Multi-gamma rows (as the post-Stage-8 dataset will be): theta is only
    identifiable with >= 2 gamma values -- at fixed gamma, A and theta are
    perfectly confounded (only A/(1-gamma)^theta is identified)."""
    rng = rng_from(SeedSequence(seed))
    cells = [f"c{i}" for i in range(n_cells)]
    t_mix = 10 ** rng.uniform(1, 5, n_cells)
    mu_min = 10 ** rng.uniform(-4, -2.5, n_cells)
    rows = {k: [] for k in ("t_mix", "mu_min", "t_cover", "gamma", "eps")}
    cell_ids = []
    for i in range(n_cells):
        for gamma in (0.45, 0.6, 0.7, 0.85):
            for eps in (0.30, 0.15, 0.08, 0.04):
                rows["t_mix"].append(t_mix[i])
                rows["mu_min"].append(mu_min[i])
                rows["t_cover"].append(3.0 * t_mix[i])
                rows["gamma"].append(gamma)
                rows["eps"].append(eps)
                cell_ids.append(cells[i])
    X = {k: np.array(v) for k, v in rows.items()}
    d_true = f1_predict(TRUE, X)
    d_obs = d_true * np.exp(rng.normal(0, noise, len(d_true)))
    return X, d_obs, np.array(cell_ids)


def test_f1_recovers_truth():
    X, d, _ = synthetic()
    fit = fit_form("F1", X, d)
    logA, logB, theta = fit["params"]
    assert abs(logA - TRUE[0]) < 0.3
    assert abs(logB - TRUE[1]) < 0.3
    assert abs(theta - TRUE[2]) < 0.4
    assert fit["sigma"] < 0.2


def test_censored_fit_unbiased():
    """Censoring the hardest 15% at their true difficulty (interval [D, inf))
    must not wreck parameter recovery -- censored likelihood handles it."""
    X, d, _ = synthetic(seed=1)
    cutoff = np.quantile(d, 0.85)
    censored = d >= cutoff
    d_cens = np.where(censored, cutoff, d)
    fit = fit_form("F1", X, d_cens, censored)
    assert abs(fit["params"][2] - TRUE[2]) < 0.6
    assert fit["n_censored"] == int(censored.sum())


def test_lr_detects_burn_in():
    X, d, _ = synthetic(seed=2)
    f0 = fit_form("F0", X, d)
    f1 = fit_form("F1", X, d)
    out = lr_test_f0_vs_f1(f0, f1)
    assert out["p_value"] < 0.01  # B=0.5 truly > 0 on this data


def test_holdout_ranks_true_form_best():
    X, d, cell_ids = synthetic(seed=3)
    censored = np.zeros(len(d), dtype=bool)
    out = holdout_comparison(X, d, censored, cell_ids, SeedSequence(9),
                             forms=["F0", "F1", "F2"], n_folds=5)
    assert out["F1"]["median_rel_error"] < out["F0"]["median_rel_error"]
    assert out["F1"]["median_rel_error"] < out["F2"]["median_rel_error"]
    assert out["F1"]["median_rel_error"] < 0.5


def test_single_gamma_requires_fixed_theta():
    """gamma_base-only data (Stage 5 reality) must refuse a free-theta fit and
    accept the pre-registered fallback theta = 4."""
    import pytest

    X, d, _ = synthetic(seed=4)
    mask = X["gamma"] == 0.6
    X1 = {k: v[mask] for k, v in X.items()}
    with pytest.raises(ValueError):
        fit_form("F1", X1, d[mask])
    fit = fit_form("F1", X1, d[mask], fix_theta=4.0)
    assert fit["theta_fixed"]
    assert abs(fit["params"][0] - TRUE[0]) < 0.3  # A recovered with theta pinned at truth


def test_burn_in_share_monotone_in_eps():
    """Under F1, burn-in share falls as eps tightens (main term grows 1/eps^2)."""
    X = {k: np.array(v) for k, v in {
        "t_mix": [1000.0] * 4, "mu_min": [1e-3] * 4, "t_cover": [3000.0] * 4,
        "gamma": [0.6] * 4, "eps": [0.30, 0.15, 0.08, 0.04],
    }.items()}
    share = burn_in_share(TRUE, X)
    assert (np.diff(share) < 0).all()
    assert 0 < share[-1] < share[0] < 1
