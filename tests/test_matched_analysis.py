"""TOST equivalence test behavior on synthetic paired differences."""

import numpy as np
import pytest
from numpy.random import SeedSequence

from qbound.analysis.matched import tost_equivalence
from qbound.seeds import rng_from


def test_equivalent_pair_detected():
    rng = rng_from(SeedSequence(0))
    diffs = rng.normal(0.0, 0.02, size=10)  # ratio ~1.00, tight
    out = tost_equivalence(diffs)
    assert out["equivalent"]
    assert 0.9 < out["ratio"] < 1.1


def test_double_difficulty_not_equivalent():
    rng = rng_from(SeedSequence(1))
    diffs = np.log(2.0) + rng.normal(0.0, 0.05, size=10)  # ratio ~2x
    out = tost_equivalence(diffs)
    assert not out["equivalent"]
    assert out["ratio"] > 1.8


def test_noisy_small_sample_inconclusive():
    """Wide scatter with few pairs must NOT be declared equivalent (TOST is
    conservative by construction -- absence of evidence isn't equivalence)."""
    rng = rng_from(SeedSequence(2))
    diffs = rng.normal(0.0, 0.5, size=4)
    out = tost_equivalence(diffs)
    assert not out["equivalent"]


def test_requires_minimum_pairs():
    with pytest.raises(ValueError):
        tost_equivalence(np.array([0.0, 0.1]))
