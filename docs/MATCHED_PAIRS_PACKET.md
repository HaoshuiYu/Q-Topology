# Stage 6 decision packet — matched pairs

**Finding (2026-07-04, exact computation):** the pre-registered
barbell-vs-WS matched-pair design is infeasible in principle. Under the
uniform policy mu(s,a) = 1/(2|E|) on every graph, so matching mu_min
means equal edge count; at equal edge count a barbell mixes 2-4x slower
than the slowest TUNABLE WS graph (k=4 ring), and the k=2 ring that is
slow enough has no rewiring dial (2-regular connected = cycle).

**Options considered:** (a) WS-vs-WS across k at equal |E| -- fully
feasible, members differ in degree, clustering, diameter (this packet's
proposal); (b) barbell-vs-barbell -- infeasible (one-parameter family at
fixed |E|); (c) relax the 5% mediator match -- rejected, breaks the frozen
TOST design; (d) new graph family -- out of registered scope.

**Recommendation:** adopt (a) as amendment AM-2. The sufficiency claim
adapts: mediators are tested as sufficient statistics across DEGREE and
local-structure variation (k, clustering, diameter all differ at matched
mediators). The barbell infeasibility itself becomes a reported structural
observation: bottleneck geometry forces slower mixing at equal occupancy
-- i.e. within near-regular families, (t_mix, mu_min) cannot be varied
fully independently into the barbell regime.

**Amendment AM-2 (appended to preregistration.yaml, 2026-07-04):**
```yaml
  - date: 2026-07-04
    id: AM-2
    scope: Stage 6 matched-pair family (design-level, pre-data for this stage)
    text: >
      The pre-registered barbell-vs-WS matched pairs are structurally
      infeasible (mediator manifolds do not intersect; evidence in
      docs/MATCHED_PAIRS_PACKET.md). Matched pairs are redefined as
      WS-vs-WS across k in {6, 10} at equal edge count (equal mu_min),
      with p tuned per member to a common t_mix within 5%. The TOST
      margin, budgets, CRN pairing, and analysis are unchanged.
```

## Part A — why barbell-vs-WS matching is infeasible (exact numbers)

| barbell (m,L) | target t_mix | k=10 ring | k=6 ring | k=4 ring | k=2 ring (rigid) |
|---|---|---|---|---|---|
| (12,6) | 676 | 7 | 43 | 186 | 1,833 |
| (20,14) | 4,068 | 54 | 355 | 1,488 | 14,802 |
| (30,30) | 19,118 | 280 | 1,830 | 7,685 | 77,016 |

Every tunable ring (k >= 4) sits BELOW the barbell target (rewiring only
speeds mixing further); the k=2 ring above it is untunable (2-regular
connected = cycle; swaps change nothing). No overlap exists.

## Part B — proposed cross-k pairs (PENDING AM-2)

| pair | edges | mu_min | t_mix target | k=6 member (n,s) | t_mix | k=10 member (n,s) | t_mix | max err |
|---|---|---|---|---|---|---|---|---|
| 0 | 600 | 8.33e-04 | 88 | (209,40) | 85 | (117,7) | 85 | 4.3% |
| 1 | 600 | 8.33e-04 | 25 | (200,104) | 25 | (121,42) | 26 | 4.0% |
| 2 | 1500 | 3.33e-04 | 544 | (498,19) | 561 | (300,6) | 552 | 3.1% |
| 3 | 1500 | 3.33e-04 | 155 | (499,67) | 154 | (293,33) | 163 | 4.9% |
| 4 | 2400 | 2.08e-04 | 1,392 | (767,33) | 1,330 | (480,4) | 1,403 | 4.4% |
| 5 | 2400 | 2.08e-04 | 398 | (800,65) | 406 | (481,20) | 396 | 2.1% |

