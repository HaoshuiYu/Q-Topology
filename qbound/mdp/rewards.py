"""Bernoulli reward tables (spec 1.5).

Mean rewards p_{s,a} ~ Uniform[0,1] drawn once per instance from reward_seed;
a visit to (s,a) returns Bernoulli(p_{s,a}). The recipe is identical for every
graph. The primary variation exists in the reward_seed according to the instance index.
"""

from __future__ import annotations

import numpy as np
from numpy.random import SeedSequence

from qbound.seeds import rng_from


def reward_means(
    n: int, k_max: int, valid: np.ndarray, seed_seq: SeedSequence
) -> np.ndarray:
    """r_bar[n, k_max] with U[0,1] means on valid actions, NaN elsewhere.

    The full (n, k_max) block is drawn before masking so the values at shared
    (s, a) coordinates do not depend on the graph's degree pattern.
    """
    rng = rng_from(seed_seq)
    r = rng.uniform(0.0, 1.0, size=(n, k_max))
    r[~valid] = np.nan
    return r
