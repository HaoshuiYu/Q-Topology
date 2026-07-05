"""Censoring policy (frozen prereg: cap per cell = forecast x 3).

The cap uses the RAW F1 forecast (A = B = 1 at the tightest eps); the 20x-median
rule is a budget-accounting device for Gate A criterion (d), not a runtime cap
(clarification prepared as amendment AM-1, docs/GATE_B_DECISION.md).
"""

from __future__ import annotations

from qbound.harness.forecast import f1_predicted_samples

CAP_MULT = 3.0


def cell_cap(t_mix: float, mu_min: float, gamma: float, eps_tight: float) -> int:
    """Per-run sample cap for a cell: 3 x raw F1 forecast at the tightest eps."""
    return int(CAP_MULT * f1_predicted_samples(t_mix, mu_min, gamma, eps_tight))


def frac_converged(censored_flags: list[bool]) -> float:
    """Fraction of observations that crossed (reported per cell, frozen prereg)."""
    if not censored_flags:
        return float("nan")
    return 1.0 - sum(censored_flags) / len(censored_flags)
