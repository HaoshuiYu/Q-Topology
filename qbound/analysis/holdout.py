"""Holdout form comparison -- the PRIMARY inference (frozen prereg).

Leave out 20% of CELLS (stratified across the mediator cloud), fit each form
on the remaining cells' rows (all eps jointly), report per-form median relative
prediction error on the held-out cells' uncensored rows; repeat 20 folds.
"""

from __future__ import annotations

import numpy as np
from numpy.random import SeedSequence

from qbound.seeds import rng_from

from .fits import fit_form
from .forms import FORMS

N_FOLDS = 20
HOLDOUT_FRAC = 0.20


def _strata(cell_ids, t_mix_by_cell) -> dict[str, int]:
    """Stratify cells by t_mix tercile so folds span the cloud."""
    cells = sorted(set(cell_ids))
    values = np.array([t_mix_by_cell[c] for c in cells])
    terciles = np.quantile(values, [1 / 3, 2 / 3])
    return {c: int(np.searchsorted(terciles, t_mix_by_cell[c])) for c in cells}


def holdout_comparison(
    X: dict,
    difficulty: np.ndarray,
    censored: np.ndarray,
    cell_ids: np.ndarray,
    seed_seq: SeedSequence,
    forms: list[str] | None = None,
    n_folds: int = N_FOLDS,
    fix_theta: float | None = None,
) -> dict:
    """X: column dict incl. t_mix/mu_min/t_cover/gamma/eps; rows = cell x eps."""
    forms = forms or list(FORMS)
    rng = rng_from(seed_seq)
    strata = _strata(cell_ids, {c: float(np.median(X["t_mix"][cell_ids == c]))
                                for c in set(cell_ids)})
    cells_by_stratum: dict[int, list] = {}
    for c, s in strata.items():
        cells_by_stratum.setdefault(s, []).append(c)

    errors: dict[str, list[float]] = {f: [] for f in forms}
    for _ in range(n_folds):
        held = []
        for s, cells in sorted(cells_by_stratum.items()):
            cells = sorted(cells)
            n_hold = max(1, round(HOLDOUT_FRAC * len(cells)))
            held += list(rng.choice(cells, size=n_hold, replace=False))
        test_mask = np.isin(cell_ids, held)
        train = {k: v[~test_mask] for k, v in X.items()}
        test = {k: v[test_mask] for k, v in X.items()}
        d_train, c_train = difficulty[~test_mask], censored[~test_mask]
        d_test, c_test = difficulty[test_mask], censored[test_mask]
        for f in forms:
            fit = fit_form(f, train, d_train, c_train, fix_theta=fix_theta)
            pred = FORMS[f]["predict"](fit["params"], test)
            obs = ~c_test
            rel = np.abs(pred[obs] - d_test[obs]) / d_test[obs]
            errors[f].append(float(np.median(rel)))

    return {
        f: {
            "median_rel_error": float(np.median(errors[f])),
            "fold_errors": errors[f],
        }
        for f in forms
    }
