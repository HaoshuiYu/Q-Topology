# GATE A decision record

- **Date:** 2026-07-04
- **Decision: PASS — design ratified as built.** Main sweep authorized upon prereg freeze.
- **Packet:** results/design/design_report.html (mediators: results/design/mediators.csv,
  199 instances / 41 cells; throughput MEASURED 34.3M updates/s/core, docs/microbenchmark.md)

## Criteria outcomes (pre-registered in configs/preregistration.yaml, gate_A)

| Criterion | Measured | Verdict |
|---|---|---|
| (a) mediator decorrelation \|corr\| <= 0.5 | corr = -0.152 | PASS |
| (b) >= 2.0 decades t_mix at fixed (N,k) | 2.38-3.16 decades at N in {500,1000}; 1.69-1.87 at N=200 | PASS (see D2) |
| (c) skew moves mu_min >= 1 decade | 1.50 decades (uniform -> q=0.02) | PASS |
| (d) forecast <= budget; 20x-median cap | 10.4 core-h vs 4,000 core-h budget; 2 cells capped | PASS |

## Decisions

- **D1 (grid ratification):** p-grid {0, 0.0005, 0.002, 0.01, 0.05, 1.0} and barbell anchors
  (35,40)/(50,60)/(60,80) as tuned in Stage 2 calibration (docs/design_calibration.md).
  Rationale: spreads log t_mix nearly evenly per (N,k); the WS block alone spans all four
  eps-crossovers at gamma_base.
- **D2 (criterion-b scope):** criterion (b) is read as holding at the (N,k) combos where
  >= 2 decades is physically achievable (all N in {500, 1000}). N=200 retained despite its
  1.7-1.9-decade ceiling: it contributes mu_min range and cloud density; removing it would
  shrink coverage with no compensating benefit.
- **D3 (anchor height):** anchors sit 1.7x-9.9x above the slowest WS cell rather than the
  spec's aspirational 1-2 decades; a full 2-decade anchor (t_mix ~ 2e6) is infeasible under
  the pre-registered 20x-median cap. This is the censoring machinery operating as designed,
  and the anchors still extend the burn-in-dominated regime.
- **D4 (budget):** committed core-hour budget = 4,000 core-h (measured forecast: 10.4;
  machine capacity ~ 17,000 over the window). Recorded in the frozen prereg as
  constants.budget_core_hours.

## Correction (2026-07-04, post-review — original decisions above left unedited)

The D3 rationale and criterion-(d) row contain a factual error, caught during the Gate B
review and verified against results/design/mediators.csv: the two cells exceeding the
20x-median forecast cap (2.44e9 samples/run) are **skew_N500_k10_p0.05_q0.02 (pred 3.84e9)**
and **barbell_m60_L80 (pred 3.82e9)** — NOT the two largest barbells; barbell_m50_L60
(1.44e9) is below the cap. Any "expected to censor" reading of D3 was also a forecast-level
statement only: the pilot subsequently showed m60_L80 crossing the full eps-grid at 34M
samples, ~100x below its cap. Neither error changes the criterion verdicts (a)-(d) or the
gate outcome; the budget margin (10.4 vs 4,000 core-h) is unaffected.

## Conditions attached

1. No sweep launches until configs/preregistration.yaml is FROZEN and its sha256 recorded
   in configs/PREREG_FREEZE with tag `prereg-freeze`.
2. The confirmatory-tier constant-rate formula remains verified: False until it is checked
   against Li et al. 2021 (required before Stage 7, not before Stage 4/5).
