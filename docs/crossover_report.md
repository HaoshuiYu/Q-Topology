# Crossover calculation (Phase 0.3)

## Analytic crossover points

`t_mix* = 1 / ((1-gamma)^3 eps^2)` — the burn-in term dominates the
main term (A = B = 1) for cells with t_mix above this value.

| gamma | eps=0.3 | eps=0.15 | eps=0.08 | eps=0.04 |
|---|---|---|---|---|
| 0.5 | 89 | 356 | 1,250 | 5,000 |
| 0.6 | 174 | 694 | 2,441 | 9,766 |
| 0.7 | 412 | 1,646 | 5,787 | 23,148 |

## Exact t_mix at planned grid endpoints (uniform policy, lazy kernel)

| cell | params | t_mix | mu_min |
|---|---|---|---|
| WS fastest | N=200, k=10, p=1.0 | 7 | 5.000e-04 |
| WS slowest planned p | N=1000, k=6, p=0.002 | 766 | 1.667e-04 |
| WS ring limit (p=0) | N=1000, k=6, p=0.0 | 20,330 | 1.667e-04 |
| barbell candidate | m=25, L=20 (N=70) | 8,943 | 8.052e-04 |

## Straddle verdict

Achievable t_mix range on endpoint cells: [7, 20,330]
(barbell anchors extend the top end above the slowest WS cell; the ratified
anchors reach 1.7x-9.9x = 0.23-1.0 decades above it, budget-limited by the
20x-median cap rule -- see docs/GATE_A_DECISION.md D3).

| gamma | eps values with t_mix* inside achievable range | count | viable (>=2) |
|---|---|---|---|
| 0.5 | [0.3, 0.15, 0.08, 0.04] | 4 | YES |
| 0.6 | [0.3, 0.15, 0.08, 0.04] | 4 | YES |
| 0.7 | [0.3, 0.15, 0.08] | 3 | YES |

## Design note for Gate A (2026-07-02 probe)

The planned p-grid's slow end (p=0.002 at N=1000, k=6) reaches only
t_mix = 766: the 2,441 and 9,766 crossovers (eps = 0.08, 0.04 at
gamma_base) would be covered by anchor cells alone. Recommendation for
the Stage 2 design iteration: add one lower disorder level
(p ~ 0.0005, or p = 0 = pure ring, t_mix = 20,330) so the WS block
itself spans the full crossover range, and size barbells near
(m=25, L=20) or larger. Spec 2.1 marks p-level tuning as free.
