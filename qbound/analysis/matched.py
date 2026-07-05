"""Matched-pair equivalence analysis (spec Stage 6, frozen prereg).

Paired log-difficulty differences (members share trajectory seeds by the CRN
contract, so instance i / seed j noise is common), TOST equivalence test
against the frozen margin: difficulty ratio within [0.8, 1.25] at alpha=0.05
-> the pair is declared indistinguishable.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import t as t_dist

MARGIN = (0.8, 1.25)
ALPHA = 0.05


def tost_equivalence(
    log_diffs: np.ndarray,
    margin: tuple[float, float] = MARGIN,
    alpha: float = ALPHA,
) -> dict:
    """TOST on paired log-difficulty differences (member_a - member_b).

    Two one-sided t-tests: H0a: mean <= log(margin[0]); H0b: mean >= log(margin[1]).
    Rejecting BOTH (max p < alpha) declares equivalence within the margin.
    """
    log_diffs = np.asarray(log_diffs, dtype=float)
    n = len(log_diffs)
    if n < 3:
        raise ValueError("need >= 3 paired differences")
    mean = float(log_diffs.mean())
    se = float(log_diffs.std(ddof=1) / np.sqrt(n))
    lo, hi = np.log(margin[0]), np.log(margin[1])
    df = n - 1
    if se == 0.0:
        inside = lo < mean < hi
        p_lower = 0.0 if inside else 1.0
        p_upper = 0.0 if inside else 1.0
    else:
        p_lower = float(1.0 - t_dist.cdf((mean - lo) / se, df))  # H0a: mean <= lo
        p_upper = float(1.0 - t_dist.cdf((hi - mean) / se, df))  # H0b: mean >= hi
    p_tost = max(p_lower, p_upper)
    return {
        "n": n,
        "mean_log_ratio": mean,
        "ratio": float(np.exp(mean)),
        "se": se,
        "p_lower": p_lower,
        "p_upper": p_upper,
        "p_tost": p_tost,
        "equivalent": bool(p_tost < alpha),
    }
