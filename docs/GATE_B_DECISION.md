# GATE B decision record

- **Date:** 2026-07-04
- **Decision: PASS — learner behavior validated; no recalibration of eps-grid, omega,
  or caps required; no prereg amendments triggered by the pilot. Main sweep authorized.**
- **Packet:** docs/GATE_B_PACKET.md (raw curves results/pilot/*.npz, manifest runs.jsonl)

## Spec Stage 4 conditions

| Condition | Result |
|---|---|
| (i) both WS pilot cells cross the entire eps-grid within cap | PASS — all 5 seeds, both cells |
| (ii) barbell crosses at least the two loose eps values | PASS — crossed ALL FOUR (34M samples vs 7.3B cap) |
| (iii) no error floors above the tightest eps | PASS — every run reached ~0.01 < 0.04, no plateaus |

## Pre-decision review

Before recording the gate, an independent adversarial review pass covered five dimensions
(kernel correctness vs spec, learner/exact-layer kernel identity, pilot analysis logic,
harness/reproducibility contracts, methodological interpretation), with each candidate
finding re-verified against the code before acceptance. Outcome:

**3 confirmed defects — all fixed same day, none affecting pilot numbers:**
1. `run_qlearning` accepted checkpoints < 1, which would silently return uninitialized
   error arrays to direct API callers (unreachable via checkpoint_grid; pilot unaffected).
   Fixed: validation added.
2. The pilot runner could overwrite raw .npz artifacts on a re-run, violating the
   append-only results rule. Fixed: existing artifacts now raise, never overwritten.
3. Pilot manifest configs omitted master_seed/gamma/instance (hash-collision risk across
   re-runs with changed settings). Fixed: full config recorded.

**Factual corrections to decision documents (verified by recomputation):**
- The two forecast-capped cells are the skew cell + barbell_m60_L80, not two barbells
  (correction appended to GATE_A_DECISION.md; ENGINEERING_LOG corrected by dated entry).
- Overstated anchor-height parenthetical in docs/crossover_report.md corrected (1.7x-9.9x,
  not "1-2 decades").
- GATE_B_PACKET cap-rule wording now states the 20x-median truncation explicitly, and
  discloses the WS pilot-cell selection metric (both land at p=1.0; slow mixing is
  exercised by the barbell at t_mix ~201k, 10x beyond the slowest WS cell).

Review findings whose automated re-verification was interrupted were re-checked manually;
all were resolved as the corrections above or found not to affect the gate conditions.

## Amendment AM-1 (appended to configs/preregistration.yaml, 2026-07-04)

Records three interpretive clarifications made at Gates A/B, none data-dependent:
criterion-(b) scope (D2), the budget number's commit timing (D4), and the cap-rule
composition (runtime caps = 3 x raw F1 forecast; the 20x-median rule is
budget-accounting only). Full text in the prereg amendments list.
