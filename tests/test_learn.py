"""Stage 3 acceptance tests (spec 3): occupancy (SACRED), brute-force
convergence, determinism, schedules, checkpoint logging."""

import numpy as np
import pytest
from numpy.random import SeedSequence

from qbound.exact import occupancy, q_star, stationary_distribution
from qbound.graphs import ring_lattice, ws_graph
from qbound.learn import checkpoint_grid, plateau_flag, poly, run_qlearning
from qbound.learn.schedules import theorem_rate
from qbound.mdp import build_mdp, reward_means, uniform_policy
from qbound.seeds import reward_seed, traj_seed


def _setup(graph, gamma, master=7, instance=0):
    mdp = build_mdp(graph, uniform_policy(graph))
    r_bar = reward_means(graph.n, graph.k_max, mdp.valid, reward_seed(master, instance))
    qs = q_star(mdp, r_bar, gamma)
    return mdp, r_bar, qs


def test_occupancy_sacred():
    """THE core invariant: empirical state-action visit frequencies over a long
    trajectory match the exact mu within 2% TV. Validates that the trajectory
    the learner experiences IS the analyzed lazy chain. Never weaken."""
    g = ws_graph(100, 6, 0.2, SeedSequence(11))
    mdp, r_bar, qs = _setup(g, gamma=0.6)
    T = 20_000_000
    out = run_qlearning(
        mdp, r_bar, qs, 0.6, poly(0.85),
        checkpoint_grid(T)[-1:], traj_seed(7, 0, 0),
    )
    pi = stationary_distribution(mdp.P_lazy)
    mu, _ = occupancy(pi, mdp.beta, mdp.valid)
    emp = out["n_visits"] / T
    tv = 0.5 * np.abs(emp[mdp.valid] - mu[mdp.valid]).sum()
    assert tv < 0.02, f"occupancy TV {tv:.4f} >= 2% -- trajectory != analyzed chain"


def test_bruteforce_convergence_small_graph():
    """6-node graph, huge budget, poly schedule -> error < 1e-3 for all seeds."""
    g = ring_lattice(6, 2)
    gamma = 0.6
    mdp, r_bar, qs = _setup(g, gamma)
    T = 400_000_000
    cps = checkpoint_grid(T)
    for seed_idx in range(3):
        out = run_qlearning(mdp, r_bar, qs, gamma, poly(0.85), cps, traj_seed(7, 0, seed_idx))
        final_err = out["errors"][-1]
        assert final_err < 1e-3, f"seed {seed_idx}: final error {final_err:.2e}"


def test_trajectory_determinism():
    g = ws_graph(50, 6, 0.05, SeedSequence(3))
    mdp, r_bar, qs = _setup(g, gamma=0.6)
    cps = checkpoint_grid(100_000)
    a = run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85), cps, traj_seed(7, 0, 4))
    b = run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85), cps, traj_seed(7, 0, 4))
    assert (a["errors"] == b["errors"]).all()
    assert (a["n_visits"] == b["n_visits"]).all()
    c = run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85), cps, traj_seed(7, 0, 5))
    assert not (a["errors"] == c["errors"]).all()


def test_error_curve_decreases():
    g = ws_graph(50, 6, 0.2, SeedSequence(9))
    mdp, r_bar, qs = _setup(g, gamma=0.6)
    cps = checkpoint_grid(2_000_000)
    out = run_qlearning(mdp, r_bar, qs, 0.6, poly(0.85), cps, traj_seed(7, 0, 0))
    errs = out["errors"]
    # late-curve median well below early-curve median
    assert np.median(errs[-10:]) < 0.25 * np.median(errs[:10])


def test_schedules():
    s = poly(0.85)
    assert s == {"kind": "poly", "omega": 0.85}
    with pytest.raises(ValueError):
        poly(0.3)
    # theorem rate (arXiv:2102.06548 eq. 52a): eta = c1 log^3(T)/((1-g) T mu_min)
    c = theorem_rate(t_total=7 * 10**8, mu_min=1e-4, gamma=0.6)
    expected = np.log(7e8) ** 3 / (0.4 * 7e8 * 1e-4)
    assert abs(c["raw_eta"] - expected) < 1e-12
    assert 0 < c["alpha"] <= 0.5
    assert c["verified"] is True  # Option B sign-off, 2026-07-04
    # small T at loose eps can push the raw formula above the clip
    c2 = theorem_rate(t_total=10**6, mu_min=1e-4, gamma=0.6)
    assert c2["clipped"] and c2["alpha"] == 0.5
    with pytest.raises(ValueError):
        theorem_rate(t_total=10**6, mu_min=1e-4, gamma=0.6, c1=1.5)


def test_checkpoint_grid_properties():
    cps = checkpoint_grid(1_000_000)
    assert cps[0] == 1
    assert cps[-1] == 1_000_000
    assert (np.diff(cps) > 0).all()
    # ratio approached from above for large t
    tail_ratios = cps[-10:] / cps[-11:-1]
    assert (tail_ratios < 1.13).all()


def test_plateau_flag():
    falling = np.geomspace(1.0, 0.01, 40)
    assert not plateau_flag(falling)
    flat = np.concatenate([np.geomspace(1.0, 0.1, 20), np.full(20, 0.1)])
    assert plateau_flag(flat)
    assert not plateau_flag(np.array([1.0, 0.5]))  # too short to judge
