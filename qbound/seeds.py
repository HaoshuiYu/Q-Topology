"""Seed hierarchy (global engineering rule 2 and 3).

Every random object derives from a named seed:

    master_seed -> (graph_seed, reward_seed, traj_seed)

Implemented with ``numpy.random.SeedSequence`` keyed by fixed domain tags, so the
mapping is stable across processes, platforms, and library versions. Never use the
global NumPy RNG anywhere in this package.

Common random numbers (CRN): ``traj_seed`` depends on (instance_index, seed_index)
ONLY -- never on cell parameters (p, k, N, gamma) -- so trajectory noise is paired
across contrasted cells.
"""

from __future__ import annotations

import numpy as np
from numpy.random import PCG64, Generator, SeedSequence

# Domain tags: fixed forever. Changing any of these invalidates all recorded runs.
_DOMAIN_GRAPH = 1
_DOMAIN_REWARD = 2
_DOMAIN_TRAJ = 3
_DOMAIN_COVER = 4


def graph_seed(master_seed: int, instance_index: int) -> SeedSequence:
    """Seed for graph construction (topology randomization + connectivity retries)."""
    return SeedSequence([master_seed, _DOMAIN_GRAPH, instance_index])


def reward_seed(master_seed: int, instance_index: int) -> SeedSequence:
    """Seed for reward-mean table. Varies only by instance index (spec 1.5)."""
    return SeedSequence([master_seed, _DOMAIN_REWARD, instance_index])


def traj_seed(master_seed: int, instance_index: int, seed_index: int) -> SeedSequence:
    """Seed for a learning trajectory.

    CRN contract: depends on (instance_index, seed_index) only. Cell parameters
    must NOT enter this function -- comparisons across cells are paired.
    """
    return SeedSequence([master_seed, _DOMAIN_TRAJ, instance_index, seed_index])


def cover_seed(master_seed: int, instance_index: int) -> SeedSequence:
    """Seed for cover-time simulation walks (exact/metrics.py)."""
    return SeedSequence([master_seed, _DOMAIN_COVER, instance_index])


def rng_from(seed_seq: SeedSequence) -> Generator:
    """The only sanctioned way to construct a Generator in this package."""
    return Generator(PCG64(seed_seq))


def integer_seed(seed_seq: SeedSequence) -> int:
    """Collapse a SeedSequence to a single uint64 (for numba kernels that take ints)."""
    return int(seed_seq.generate_state(1, dtype=np.uint64)[0])
