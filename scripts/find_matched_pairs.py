"""Stage 6: matched-pair feasibility evidence + the proposed cross-k design.

Part A (evidence): for representative barbell targets, show exactly why no WS
partner exists (per-k ring ceilings vs target; k=2 rigidity).

Part B (adopted as amendment AM-2): construct 6 WS-vs-WS pairs --
k=6 vs k=10 at equal |E| (equal mu_min), p tuned per side to a common t_mix
target -- 3 edge-count levels x 2 mixing levels, spanning the feasible cloud.

Writes docs/MATCHED_PAIRS_PACKET.md + configs/grids/matched.yaml (PROPOSED).
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import yaml
from numpy.random import SeedSequence

from qbound.graphs.matching import _ws_mediators, barbell_target, match_ws

SEARCH_SEED = 20260704
EVIDENCE_BARBELLS = [(12, 6), (20, 14), (30, 30)]
EDGE_LEVELS = [600, 1500, 2400]        # mu_min = 8.3e-4, 3.3e-4, 2.1e-4
TMIX_FRACTIONS = [0.7, 0.2]            # of the binding (k=10) ring ceiling


def evidence() -> list[str]:
    lines = [
        "## Part A — why barbell-vs-WS matching is infeasible (exact numbers)",
        "",
        "| barbell (m,L) | target t_mix | k=10 ring | k=6 ring | k=4 ring | k=2 ring (rigid) |",
        "|---|---|---|---|---|---|",
    ]
    for m, L in EVIDENCE_BARBELLS:
        t = barbell_target(m, L)
        n_edges = m * (m - 1) + L + 1
        cells = []
        for k in (10, 6, 4, 2):
            n = max(round(2 * n_edges / k), k + 2)
            ring, _ = _ws_mediators(n, k, 0, SeedSequence([SEARCH_SEED, m, k]))
            cells.append(f"{ring:,}")
            print(f"evidence: barbell({m},{L}) t_mix={t['t_mix']:,}; k={k} ring={ring:,}", flush=True)
        lines.append(f"| ({m},{L}) | {t['t_mix']:,} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Every tunable ring (k >= 4) sits BELOW the barbell target (rewiring only",
        "speeds mixing further); the k=2 ring above it is untunable (2-regular",
        "connected = cycle; swaps change nothing). No overlap exists.",
        "",
    ]
    return lines


def proposed_pairs() -> tuple[list[str], list[dict]]:
    lines = [
        "## Part B — proposed cross-k pairs (PENDING AM-2)",
        "",
        "| pair | edges | mu_min | t_mix target | k=6 member (n,s) | t_mix | k=10 member (n,s) | t_mix | max err |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    pairs = []
    pid = 0
    for n_edges in EDGE_LEVELS:
        mu = 1.0 / (2 * n_edges)
        n10 = round(2 * n_edges / 10)
        ring10, _ = _ws_mediators(n10, 10, 0, SeedSequence([SEARCH_SEED, n_edges, 10]))
        for frac in TMIX_FRACTIONS:
            target_tmix = frac * ring10   # k=10 ring is the binding ceiling
            print(f"pair {pid}: |E|={n_edges}, target t_mix={target_tmix:,.0f}", flush=True)
            a = match_ws(target_tmix, mu, SeedSequence([SEARCH_SEED, pid, 6]),
                         k_candidates=(6,), verbose=True)
            b = match_ws(target_tmix, mu, SeedSequence([SEARCH_SEED, pid, 10]),
                         k_candidates=(10,), verbose=True)
            if a is None or b is None:
                lines.append(f"| {pid} | {n_edges} | {mu:.2e} | {target_tmix:,.0f} | UNMATCHED | | | | |")
                print(f"  pair {pid}: UNMATCHED", flush=True)
            else:
                err = max(a["tmix_rel_err"], b["tmix_rel_err"], a["mu_rel_err"], b["mu_rel_err"])
                lines.append(
                    f"| {pid} | {n_edges} | {mu:.2e} | {target_tmix:,.0f} "
                    f"| ({a['n']},{a['s']}) | {a['t_mix']:,} "
                    f"| ({b['n']},{b['s']}) | {b['t_mix']:,} | {err:.1%} |"
                )
                pairs.append({
                    "pair_id": pid,
                    "target_t_mix": float(target_tmix), "mu_min": mu,
                    "member_a": {"n": a["n"], "k": 6, "p": a["p"], "t_mix": a["t_mix"]},
                    "member_b": {"n": b["n"], "k": 10, "p": b["p"], "t_mix": b["t_mix"]},
                })
                print(f"  pair {pid}: matched, max err {err:.1%}", flush=True)
            pid += 1
    lines.append("")
    return lines, pairs


def main() -> None:
    header = [
        "# Stage 6 decision packet — matched pairs",
        "",
        "**Finding (2026-07-04, exact computation):** the pre-registered",
        "barbell-vs-WS matched-pair design is infeasible in principle. Under the",
        "uniform policy mu(s,a) = 1/(2|E|) on every graph, so matching mu_min",
        "means equal edge count; at equal edge count a barbell mixes 2-4x slower",
        "than the slowest TUNABLE WS graph (k=4 ring), and the k=2 ring that is",
        "slow enough has no rewiring dial (2-regular connected = cycle).",
        "",
        "**Options considered:** (a) WS-vs-WS across k at equal |E| -- fully",
        "feasible, members differ in degree, clustering, diameter (this packet's",
        "proposal); (b) barbell-vs-barbell -- infeasible (one-parameter family at",
        "fixed |E|); (c) relax the 5% mediator match -- rejected, breaks the frozen",
        "TOST design; (d) new graph family -- out of registered scope.",
        "",
        "**Recommendation:** adopt (a) as amendment AM-2. The sufficiency claim",
        "adapts: mediators are tested as sufficient statistics across DEGREE and",
        "local-structure variation (k, clustering, diameter all differ at matched",
        "mediators). The barbell infeasibility itself becomes a reported structural",
        "observation: bottleneck geometry forces slower mixing at equal occupancy",
        "-- i.e. within near-regular families, (t_mix, mu_min) cannot be varied",
        "fully independently into the barbell regime.",
        "",
        "**Amendment AM-2 (appended to preregistration.yaml, 2026-07-04):**",
        "```yaml",
        "  - date: 2026-07-04",
        "    id: AM-2",
        "    scope: Stage 6 matched-pair family (design-level, pre-data for this stage)",
        "    text: >",
        "      The pre-registered barbell-vs-WS matched pairs are structurally",
        "      infeasible (mediator manifolds do not intersect; evidence in",
        "      docs/MATCHED_PAIRS_PACKET.md). Matched pairs are redefined as",
        "      WS-vs-WS across k in {6, 10} at equal edge count (equal mu_min),",
        "      with p tuned per member to a common t_mix within 5%. The TOST",
        "      margin, budgets, CRN pairing, and analysis are unchanged.",
        "```",
        "",
    ]
    ev = evidence()
    prop, pairs = proposed_pairs()
    (REPO / "docs/MATCHED_PAIRS_PACKET.md").write_text(
        "\n".join(header + ev + prop) + "\n", encoding="utf-8"
    )

    grid = {
        "status": "adopted as amendment AM-2 (2026-07-04)",
        "master_seed": 20260702,
        "gamma_base": 0.6,
        "budget": {"instances": 5, "seeds": 30},
        "pairs": pairs,
    }
    with open(REPO / "configs/grids/matched.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(grid, f, sort_keys=False)
    print(f"\nwrote docs/MATCHED_PAIRS_PACKET.md and configs/grids/matched.yaml "
          f"({len(pairs)}/6 pairs matched)")


if __name__ == "__main__":
    main()
