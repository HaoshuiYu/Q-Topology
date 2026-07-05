"""Stage 2 tests: grid enumeration and compute forecast."""

import numpy as np
import pytest

from qbound.harness.forecast import CAP_FACTOR, f1_predicted_samples, forecast
from qbound.harness.grid import build_cell_instance, enumerate_cells

GRID = {
    "gamma_base": 0.6,
    "ws_block": {
        "N": [200, 500],
        "k": [6, 10],
        "p": [0.01, 1.0],
        "instances": 5,
        "seeds": 30,
    },
    "barbell_anchors": {
        "configs": [{"m": 10, "L": 5}, {"m": 12, "L": 8}],
        "instances": 3,
        "seeds": 15,
    },
    "skew_slice": {
        "cell": {"N": 500, "k": 10, "p": 0.05},
        "q": ["uniform", 0.02],
        "instances": 5,
        "seeds": 30,
    },
}


def test_enumerate_counts_and_unique_ids():
    cells = enumerate_cells(GRID)
    # 2 N x 2 k x 2 p = 8 WS + 2 barbell + 2 skew = 12
    assert len(cells) == 12
    assert len({c["cell_id"] for c in cells}) == 12
    assert sum(c["family"] == "barbell" for c in cells) == 2
    assert sum("skew" in c["tags"] for c in cells) == 2


def test_skew_slice_policies():
    cells = enumerate_cells(GRID)
    skew = [c for c in cells if "skew" in c["tags"]]
    kinds = {c["policy"]["kind"] for c in skew}
    assert kinds == {"uniform", "skewed"}


def test_build_cell_instance_deterministic():
    cells = enumerate_cells(GRID)
    ws = next(c for c in cells if c["family"] == "ws")
    g1, mdp1, r1 = build_cell_instance(ws, 0, master_seed=99)
    g2, mdp2, r2 = build_cell_instance(ws, 0, master_seed=99)
    assert (mdp1.P_lazy == mdp2.P_lazy).all()
    assert np.array_equal(r1, r2, equal_nan=True)
    # different instance -> different graph or rewards
    _, mdp3, r3 = build_cell_instance(ws, 1, master_seed=99)
    assert not np.array_equal(r1, r3, equal_nan=True)


def test_f1_predicted_samples_analytic():
    # mu_min=1e-3, gamma=0.6, eps=0.04: main = 1/(1e-3 * 0.4^4 * 0.0016)
    main = 1.0 / (1e-3 * 0.4**4 * 0.04**2)
    burn = 500.0 / (1e-3 * 0.4)
    assert f1_predicted_samples(500.0, 1e-3, 0.6, 0.04) == pytest.approx(main + burn)


def test_forecast_cap_rule():
    cells = [
        dict(cell_id=f"c{i}", t_mix=10.0, mu_min=1e-3, gamma=0.6,
             instances=1, seeds=1)
        for i in range(9)
    ]
    # one pathological cell far above 20x median
    cells.append(
        dict(cell_id="huge", t_mix=10.0, mu_min=1e-9, gamma=0.6,
             instances=1, seeds=1)
    )
    out = forecast(cells, eps_tight=0.04, updates_per_sec=5e6)
    assert out["n_capped_cells"] == 1
    huge = next(r for r in out["cells"] if r["cell_id"] == "huge")
    assert huge["capped"]
    assert huge["pred_samples_effective"] == pytest.approx(
        CAP_FACTOR * out["median_pred_samples_per_run"]
    )
    assert out["core_hours"] > 0
