"""Determinism and common-random-numbers contracts (global rules 2-3)."""

import numpy as np

from qbound.seeds import graph_seed, reward_seed, rng_from, traj_seed


def test_bit_identical_streams():
    a = rng_from(traj_seed(123, 0, 5)).random(1000)
    b = rng_from(traj_seed(123, 0, 5)).random(1000)
    assert (a == b).all()


def test_domain_separation():
    """Graph, reward, and traj streams from the same master must differ."""
    master, inst = 123, 0
    g = rng_from(graph_seed(master, inst)).random(100)
    r = rng_from(reward_seed(master, inst)).random(100)
    t = rng_from(traj_seed(master, inst, 0)).random(100)
    assert not (g == r).all()
    assert not (g == t).all()
    assert not (r == t).all()


def test_traj_seed_is_cell_independent():
    """CRN: traj_seed takes only (master, instance, seed_index) -- the signature
    itself enforces that cell parameters cannot enter. Distinct indices differ."""
    s1 = rng_from(traj_seed(123, 0, 0)).random(100)
    s2 = rng_from(traj_seed(123, 0, 1)).random(100)
    s3 = rng_from(traj_seed(123, 1, 0)).random(100)
    assert not (s1 == s2).all()
    assert not (s1 == s3).all()


def test_instance_separation():
    g0 = rng_from(graph_seed(9, 0)).random(100)
    g1 = rng_from(graph_seed(9, 1)).random(100)
    assert not (g0 == g1).all()
