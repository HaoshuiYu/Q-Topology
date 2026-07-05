"""Stage 6 tests: matching search + the structural infeasibility finding."""

from numpy.random import SeedSequence

from qbound.graphs import barbell_graph
from qbound.graphs.matching import (
    _ws_mediators,
    barbell_target,
    exact_mediators,
    match_ws,
)


def test_uniform_policy_mu_is_inverse_double_edges():
    """mu(s,a) = 1/(2|E|) for every pair under the uniform policy."""
    g = barbell_graph(10, 5)
    _, mu_min = exact_mediators(g)
    n_edges = 10 * 9 + 5 + 1  # m(m-1) + L + 1
    assert abs(mu_min - 1.0 / (2 * n_edges)) < 1e-15


def test_k2_has_no_rewiring_dial():
    """A connected 2-regular graph is a cycle: double-edge swaps at k=2 can
    only produce another cycle, so t_mix is invariant in swap count. This is
    the rigidity fact behind the barbell-matching infeasibility."""
    t0, _ = _ws_mediators(60, 2, 0, SeedSequence(3))
    t8, _ = _ws_mediators(60, 2, 8, SeedSequence(3))
    assert t0 == t8


def test_barbell_ws_matching_infeasible():
    """Documented structural finding: no WS graph matches a barbell target
    within 5% on both mediators (docs/MATCHED_PAIRS_PACKET.md)."""
    target = barbell_target(12, 6)
    ws = match_ws(target["t_mix"], target["mu_min"], SeedSequence(1))
    assert ws is None


def test_cross_k_pair_feasible():
    """The AM-2 design: WS(k=6) vs WS(k=10) at equal |E|, p tuned on each side
    to a common t_mix target, both within 5%."""
    n_edges = 300
    mu = 1.0 / (2 * n_edges)
    ring6, _ = _ws_mediators(100, 6, 0, SeedSequence(4))
    ring10, _ = _ws_mediators(60, 10, 0, SeedSequence(5))
    target_tmix = 0.5 * min(ring6, ring10)
    a = match_ws(target_tmix, mu, SeedSequence(6), k_candidates=(6,))
    b = match_ws(target_tmix, mu, SeedSequence(7), k_candidates=(10,))
    assert a is not None and b is not None
    assert a["tmix_rel_err"] <= 0.05 and b["tmix_rel_err"] <= 0.05
    assert a["mu_rel_err"] <= 0.05 and b["mu_rel_err"] <= 0.05
    # the two members really are structurally different
    assert a["k"] != b["k"]
