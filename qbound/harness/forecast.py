"""Compute forecast for GATE A (spec 2.3).

Predicted samples per run = F1 evaluated with assumed constants A = B = 1 at
the tightest eps:

    n_hat = 1/(mu_min (1-gamma)^4 eps^2) + t_mix/(mu_min (1-gamma))

Total = sum over cells x instances x seeds. Converted to core-hours via a
measured throughput (updates/sec/core); until the Stage 3 microbenchmark
exists, callers pass the prereg target 5e6 and the report flags it as assumed.

Single-cell cap rule (prereg gate_A.d): cap = 20x the median cell's predicted
per-run samples; cells above the cap are flagged and their forecast contribution
is truncated at the cap (they will be censored in the real sweep, not run to
completion).
"""

from __future__ import annotations

CAP_FACTOR = 20.0


def f1_predicted_samples(
    t_mix: float, mu_min: float, gamma: float, eps: float,
    A: float = 1.0, B: float = 1.0,
) -> float:
    main = A / (mu_min * (1.0 - gamma) ** 4 * eps**2)
    burn_in = B * t_mix / (mu_min * (1.0 - gamma))
    return main + burn_in


def forecast(
    cell_mediators: list[dict],
    eps_tight: float,
    updates_per_sec: float,
) -> dict:
    """cell_mediators: one dict per cell with keys
    cell_id, t_mix, mu_min (cell medians over instances), gamma, instances, seeds.

    Returns per-cell predictions and grid totals, with the cap rule applied.
    """
    import numpy as np

    rows = []
    for c in cell_mediators:
        n_hat = f1_predicted_samples(c["t_mix"], c["mu_min"], c["gamma"], eps_tight)
        rows.append({**c, "pred_samples_per_run": n_hat})

    med = float(np.median([r["pred_samples_per_run"] for r in rows]))
    cap = CAP_FACTOR * med
    total_samples = 0.0
    for r in rows:
        r["capped"] = r["pred_samples_per_run"] > cap
        r["pred_samples_effective"] = min(r["pred_samples_per_run"], cap)
        r["cell_total_samples"] = (
            r["pred_samples_effective"] * r["instances"] * r["seeds"]
        )
        total_samples += r["cell_total_samples"]

    return {
        "eps_tight": eps_tight,
        "median_pred_samples_per_run": med,
        "single_run_cap": cap,
        "n_cells": len(rows),
        "n_capped_cells": sum(r["capped"] for r in rows),
        "total_samples": total_samples,
        "updates_per_sec_assumed": updates_per_sec,
        "core_hours": total_samples / updates_per_sec / 3600.0,
        "cells": rows,
    }
