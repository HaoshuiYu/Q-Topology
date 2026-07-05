"""Profile-likelihood CI behavior on synthetic ground truth (true theta = 4)."""

import numpy as np
from numpy.random import SeedSequence

from qbound.analysis.profile import exclusion_statement, profile_theta
from tests.test_analysis import TRUE, synthetic


def test_profile_brackets_truth_and_excludes_far_values():
    X, d, _ = synthetic(n_cells=20, noise=0.10, seed=11)
    prof = profile_theta(X, d, theta_grid=np.arange(1.0, 7.01, 0.25))
    assert prof["ci_lo"] <= TRUE[2] <= prof["ci_hi"]
    # multi-gamma data must exclude wildly wrong exponents
    assert prof["ci_lo"] > 1.5
    assert prof["ci_hi"] < 6.5
    stmt = exclusion_statement(prof)
    assert "exclude" in stmt and "consistent with" in stmt


def test_profile_is_smooth_near_minimum():
    X, d, _ = synthetic(n_cells=15, noise=0.08, seed=12)
    prof = profile_theta(X, d, theta_grid=np.arange(2.0, 6.01, 0.5))
    nll = np.array(prof["profile_nll"])
    # minimum strictly inside the grid, higher at both ends
    i = nll.argmin()
    assert 0 < i < len(nll) - 1
    assert nll[0] > nll[i] + 1 and nll[-1] > nll[i] + 1
