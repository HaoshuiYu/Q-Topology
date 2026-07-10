# Amendment AM-3 packet: confirmatory-tier deliverable (FINAL — ready to append)

Status: numbers filled from docs/confirmatory_b2.md (2026-07-10). Paste the
yaml block below into the prereg amendments list.

## Situation

The frozen prereg defines confirmatory agreement as "conclusions agree in sign
and rough magnitude (fitted burn-in share moves the same direction with eps and
F-ranking unchanged)" — presupposing that runs under the target theorem's
constant rate converge below the eps targets so that difficulties and fits can
be extracted. Empirically they do not at registered budgets: the theorem's
coupled (T, eta) prescription floors above both targets at T = 3x forecast
(all 10 Option-B batches censored; docs/confirmatory_analysis.md), and the B'
ladder shows first crossings only at the top rung (j=4, 64-256x the registered
budget) for the five eps=0.15 batches — overheads 3.1x-5.5x relative to the
polynomial schedule at equal reliability — with all five eps=0.04 combinations
never crossing within the 256x ladder (overhead lower bounds ~15x-45x).

## Proposed amendment text (paste into preregistration.yaml amendments list)

```yaml
  - date: 2026-07-10
    id: AM-3
    scope: confirmatory-tier deliverable redefinition (outcome-driven; procedure unchanged)
    text: >
      The confirmatory tier's registered agreement criterion is not computable
      as written: under the target theorem's constant rate (eq. 52a) at
      registered budgets, the error floors above both eps targets (all batches
      censored; Option B outcome), so no confirmatory difficulties or fits
      exist to compare. The tier's deliverable is redefined as the measured
      cost of the theorem's schedule: (i) the Option-B floor table, and
      (ii) the B' ladder's first-crossing sample sizes (or lower bounds where
      the ladder is exhausted), reported as overhead relative to the
      polynomial schedule at equal reliability. The step-size objection is
      addressed by these measurements; the exploratory tier's conclusions
      stand on their own, with the schedule-dependence of the burn-in-share
      direction checked on whatever B' batches converged.
```

## Why this preserves the tier's function

The tier exists to defend the exploratory results against "you measured a
different schedule than the theorem analyzes." The redefined deliverable
answers that objection with data: the analyzed schedule was run, its behavior
at every feasible budget is characterized, and its cost relative to the
practical schedule is quantified in the theorem's own native setting.
