"""Phase 0.3 crossover calculation (committed notebook-equivalent).

Using F1 with the (1-gamma)^4 main term, the two terms trade places at

    t_mix* ~= 1 / ((1-gamma)^3 * eps^2)

(the ratio of main term to burn-in term at A = B = 1). The design is viable
for a given (gamma, eps-grid) if the ACHIEVABLE t_mix range on the planned
grid straddles t_mix* for >= 2 eps values.

Usage:
    python scripts/crossover_calc.py            # analytic table only (fast)
    python scripts/crossover_calc.py --graphs   # + exact t_mix on planned endpoint cells

Writes docs/crossover_report.md; run with --graphs before freezing the prereg.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

GAMMA_CANDIDATES = [0.5, 0.6, 0.7]
EPS_GRID = [0.30, 0.15, 0.08, 0.04]

# Endpoint cells of the planned grid (configs/grids/main.yaml, spec 2.1):
# fastest-mixing WS cell, slowest WS cell, and a barbell anchor candidate.
ENDPOINT_CELLS = [
    ("WS fastest", dict(kind="ws", n=200, k=10, p=1.0)),
    ("WS slowest planned p", dict(kind="ws", n=1000, k=6, p=0.002)),
    ("WS ring limit (p=0)", dict(kind="ws", n=1000, k=6, p=0.0)),
    ("barbell candidate", dict(kind="barbell", m=25, L=20)),
]


def t_mix_star(gamma: float, eps: float) -> float:
    return 1.0 / ((1.0 - gamma) ** 3 * eps**2)


def analytic_table() -> list[str]:
    lines = [
        "## Analytic crossover points",
        "",
        "`t_mix* = 1 / ((1-gamma)^3 eps^2)` — the burn-in term dominates the",
        "main term (A = B = 1) for cells with t_mix above this value.",
        "",
        "| gamma | " + " | ".join(f"eps={e}" for e in EPS_GRID) + " |",
        "|---|" + "---|" * len(EPS_GRID),
    ]
    for g in GAMMA_CANDIDATES:
        row = [f"{t_mix_star(g, e):,.0f}" for e in EPS_GRID]
        lines.append(f"| {g} | " + " | ".join(row) + " |")
    lines.append("")
    return lines


def exact_endpoints() -> tuple[list[str], float, float]:
    from numpy.random import SeedSequence

    from qbound.exact import mixing_time, occupancy, stationary_distribution
    from qbound.graphs import barbell_graph, ws_graph
    from qbound.mdp import build_mdp, uniform_policy

    lines = ["## Exact t_mix at planned grid endpoints (uniform policy, lazy kernel)", ""]
    lines.append("| cell | params | t_mix | mu_min |")
    lines.append("|---|---|---|---|")
    tmix_values = []
    for label, cfg in ENDPOINT_CELLS:
        if cfg["kind"] == "ws":
            g = ws_graph(cfg["n"], cfg["k"], cfg["p"], SeedSequence(20260702))
            params = f"N={cfg['n']}, k={cfg['k']}, p={cfg['p']}"
        else:
            g = barbell_graph(cfg["m"], cfg["L"])
            params = f"m={cfg['m']}, L={cfg['L']} (N={g.n})"
        mdp = build_mdp(g, uniform_policy(g))
        pi = stationary_distribution(mdp.P_lazy)
        tm = mixing_time(mdp.P_lazy, pi)
        _, mu_min = occupancy(pi, mdp.beta, mdp.valid)
        tmix_values.append(tm)
        lines.append(f"| {label} | {params} | {tm:,} | {mu_min:.3e} |")
        print(f"  {label}: t_mix = {tm:,}, mu_min = {mu_min:.3e}", flush=True)
    lines.append("")
    return lines, min(tmix_values), max(tmix_values)


def straddle_verdict(t_lo: float, t_hi: float) -> list[str]:
    lines = [
        "## Straddle verdict",
        "",
        f"Achievable t_mix range on endpoint cells: [{t_lo:,.0f}, {t_hi:,.0f}]",
        "(barbell anchors extend the top end above the slowest WS cell; the ratified",
        "anchors reach 1.7x-9.9x = 0.23-1.0 decades above it, budget-limited by the",
        "20x-median cap rule -- see docs/GATE_A_DECISION.md D3).",
        "",
        "| gamma | eps values with t_mix* inside achievable range | count | viable (>=2) |",
        "|---|---|---|---|",
    ]
    for g in GAMMA_CANDIDATES:
        inside = [e for e in EPS_GRID if t_lo <= t_mix_star(g, e) <= t_hi]
        ok = "YES" if len(inside) >= 2 else "no"
        lines.append(f"| {g} | {inside} | {len(inside)} | {ok} |")
    lines.append("")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--graphs", action="store_true", help="compute exact t_mix endpoints")
    args = ap.parse_args()

    out = ["# Crossover calculation (Phase 0.3)", ""]
    out += analytic_table()
    if args.graphs:
        endpoint_lines, t_lo, t_hi = exact_endpoints()
        out += endpoint_lines
        out += straddle_verdict(t_lo, t_hi)
        out += [
            "## Design note for Gate A (2026-07-02 probe)",
            "",
            "The planned p-grid's slow end (p=0.002 at N=1000, k=6) reaches only",
            "t_mix = 766: the 2,441 and 9,766 crossovers (eps = 0.08, 0.04 at",
            "gamma_base) would be covered by anchor cells alone. Recommendation for",
            "the Stage 2 design iteration: add one lower disorder level",
            "(p ~ 0.0005, or p = 0 = pure ring, t_mix = 20,330) so the WS block",
            "itself spans the full crossover range, and size barbells near",
            "(m=25, L=20) or larger. Spec 2.1 marks p-level tuning as free.",
            "",
        ]
    else:
        out += ["(run with --graphs to add exact endpoint t_mix and the straddle verdict)", ""]

    dest = REPO / "docs" / "crossover_report.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
