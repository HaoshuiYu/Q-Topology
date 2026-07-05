"""Checkpoint grid and plateau detection (spec 3.3)."""

from __future__ import annotations

import math

import numpy as np

CHECKPOINT_RATIO = 1.12
PLATEAU_WINDOW = 10
PLATEAU_REL_IMPROVEMENT = 0.01


def checkpoint_grid(t_max: int, ratio: float = CHECKPOINT_RATIO) -> np.ndarray:
    """Geometric grid of sample counts (ratio 1.12), always ending at t_max."""
    if t_max < 1:
        raise ValueError("t_max >= 1")
    ts = []
    v = 1
    while v < t_max:
        ts.append(v)
        v = max(v + 1, math.ceil(v * ratio))
    ts.append(t_max)
    return np.array(ts, dtype=np.int64)


def plateau_flag(errors: np.ndarray) -> bool:
    """Error-floor flag: median of the last PLATEAU_WINDOW checkpoints improved
    < 1% relative to the median of the window before it."""
    w = PLATEAU_WINDOW
    if len(errors) < 2 * w:
        return False
    recent = float(np.median(errors[-w:]))
    prior = float(np.median(errors[-2 * w : -w]))
    if prior <= 0:
        return True
    return (prior - recent) / prior < PLATEAU_REL_IMPROVEMENT
