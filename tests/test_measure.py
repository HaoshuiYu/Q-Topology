"""Stage 5 tests: quantile-at-T difficulty, censoring, parallel executor."""

import numpy as np
from numpy.random import SeedSequence

from qbound.harness.executor import run_pending_parallel
from qbound.harness.forecast import f1_predicted_samples
from qbound.harness.manifest import Manifest
from qbound.measure import (
    cell_cap,
    cell_difficulty,
    crossing_time,
    frac_converged,
    instance_difficulty,
    quantile_curve,
)


def test_quantile_curve_order_statistic():
    # 10 seeds; 90% quantile = ceil(0.9*10) = 9th smallest = 9.0
    errors = np.tile(np.arange(1, 11, dtype=float)[:, None], (1, 3))
    q = quantile_curve(errors, delta=0.10)
    assert (q == 9.0).all()
    # 30 seeds: 27th smallest
    errors30 = np.tile(np.arange(1, 31, dtype=float)[:, None], (1, 2))
    assert (quantile_curve(errors30, delta=0.10) == 27.0).all()


def test_crossing_and_censoring():
    cps = np.array([1, 10, 100, 1000])
    q = np.array([1.0, 0.5, 0.2, 0.05])
    d, cens = crossing_time(cps, q, eps=0.2)
    assert (d, cens) == (100.0, False)
    d, cens = crossing_time(cps, q, eps=0.01)
    assert (d, cens) == (1000.0, True)


def test_instance_and_cell_difficulty():
    cps = np.array([1, 10, 100, 1000])
    # 5 seeds, monotone curves; seed 4 is slow
    errors = np.array([
        [1.0, 0.3, 0.1, 0.01],
        [1.0, 0.3, 0.1, 0.01],
        [1.0, 0.3, 0.1, 0.01],
        [1.0, 0.3, 0.1, 0.01],
        [1.0, 0.9, 0.5, 0.30],
    ])
    inst = instance_difficulty(cps, errors, eps_grid=[0.3, 0.01], delta=0.10)
    # 90% quantile with 5 seeds tracks the slowest seed (method='higher')
    assert inst[0.3]["difficulty"] == 1000.0 and not inst[0.3]["censored"]
    assert inst[0.01]["censored"]

    cell = cell_difficulty([inst, inst, inst], [0.3, 0.01], SeedSequence(0))
    assert cell[0.3]["difficulty_median"] == 1000.0
    assert cell[0.01]["n_censored"] == 3
    # bootstrap determinism
    cell2 = cell_difficulty([inst, inst, inst], [0.3, 0.01], SeedSequence(0))
    assert cell == cell2


def test_cell_cap_is_3x_raw_forecast():
    t_mix, mu_min, gamma, eps = 100.0, 1e-4, 0.6, 0.04
    assert cell_cap(t_mix, mu_min, gamma, eps) == int(
        3.0 * f1_predicted_samples(t_mix, mu_min, gamma, eps)
    )


def test_frac_converged():
    assert frac_converged([False, False, True, False]) == 0.75


def _parallel_worker(cfg, artifact_path):
    import numpy as np

    np.savez(artifact_path, x=np.array([cfg["i"]]))
    return {"val": cfg["i"]}


def test_run_pending_parallel_resumes(tmp_path):
    manifest = Manifest(tmp_path / "runs.jsonl")
    configs = [{"i": i} for i in range(6)]
    counts = run_pending_parallel(
        manifest, configs, _parallel_worker, tmp_path / "art", max_workers=3
    )
    assert counts == {"skipped": 0, "done": 6, "failed": 0}
    counts = run_pending_parallel(
        manifest, configs, _parallel_worker, tmp_path / "art", max_workers=3
    )
    assert counts == {"skipped": 6, "done": 0, "failed": 0}
    assert len(manifest.completed_hashes()) == 6
