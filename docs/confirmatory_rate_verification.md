# Confirmatory-tier constant rate: verification against the target theorem

Source: Li, Cai, Chen, Wei, Chi, "Is Q-Learning Minimax Optimal? A Tight Sample
Complexity Analysis" (arXiv:2102.06548v4; Operations Research 72(1), 2024),
Section 5.2, Theorem 4 — the registered target ("2021 asynchronous refinement",
the first (1-gamma)^4 result for asynchronous Q-learning).

## Theorem 4, quoted verbatim (asynchronous Q-learning)

> Consider any delta in (0,1), eps in (0,1], gamma in [1/2, 1). Suppose that for
> any 0 <= t <= T, the learning rates satisfy
>
>     eta_t == eta = c1 * log^3(T) / ((1-gamma) * T * mu_min)          (52a)
>
> for some universal constant 0 < c1 <= 1. Assume the total number of
> iterations T obeys
>
>     T >= c2 * log^2(|S||A|T/delta) / mu_min
>            * max{ log^3(T) / ((1-gamma)^4 eps^2), t_mix / (1-gamma) }  (52b)
>
> for some sufficiently large universal constant c2 > 0. If the initialization
> obeys 0 <= Q_0 <= 1/(1-gamma), then asynchronous Q-learning satisfies
> max_{s,a} |Q_T(s,a) - Q*(s,a)| <= eps with probability at least 1 - delta.

Resulting sample complexity (their eq. 54): O~( 1/(mu_min (1-gamma)^4 eps^2)
+ t_mix/(mu_min (1-gamma)) ) — exactly the frozen F1.

## Finding: the placeholder in learn/schedules.py was structurally wrong

The placeholder alpha = c1 * min((1-gamma)^4 eps^2, c2/t_mix) mimicked the
OLDER theorem (arXiv:2006.03041, whose main term is (1-gamma)^5 — cited as
Li et al. 2022c inside the target paper). The registered target's rate (52a)
has a different shape entirely: eta ~ log^3(T) / ((1-gamma) T mu_min), with
eps entering only through the choice of T. The placeholder is replaced by
`theorem_rate` implementing (52a) verbatim.

## Instantiation decision (requires sign-off before Stage 7 runs)

The theorem's constants c1, c2 are unspecified universal constants, and
plugging c2 = 1 with all log factors into (52b) yields T ~ 1e15 for our
hardest cells — infeasible, and (per the main sweep) ~5 orders of magnitude
beyond what convergence empirically requires.

- **Option A (theorem-faithful T from 52b, c2 = 1): infeasible.** ~1e15
  samples per run on corner cells.
- **Option B (recommended): rate formula faithful, T at our registered scale.**
  Set T = the tier's censoring cap (3x the F1 forecast at the target eps,
  identical to the exploratory tier's cap rule), then eta = c1 log^3(T) /
  ((1-gamma) T mu_min) with c1 = 1, natural logs, eta clipped to <= 0.5
  (the theorem presumes T large enough that eta << 1; at loose eps and small
  T the raw formula can exceed 1). This tests the theorem's schedule SHAPE —
  constant, mu_min- and T-coupled — at a realizable scale.
- **Option C (keep the old min-form placeholder): rejected** — wrong theorem.

Consequences of Option B for interpretation: the confirmatory tier validates
that conclusions (form ranking, burn-in direction) are not artifacts of the
poly schedule, under the target theorem's own rate structure; it does not
validate the theorem's unspecified universal constants, which no experiment
at feasible scale can.

- [x] Sign-off recorded 2026-07-04: Option B adopted, c1 = 1, delta = 0.1,
      eta clip 0.5. The `verified` flag in learn/schedules.py is flipped by
      this commit; the tier launches with these settings.

## Addendum (2026-07-04, after the Option B runs): outcome and escalation B'

Outcome: all 10 (cell, eps) batches CENSORED — the 90%-quantile plateaus above
the target eps (docs/confirmatory_analysis.md). Diagnosis: eta(T) at
T = 3x forecast is 3-4 orders of magnitude larger than eta at the theorem's
own (infeasible) T; constant-rate Q-learning at large eta floors at a noise
level above eps. This is a real, reportable property of the theorem's rate at
realizable scales, not an implementation defect (the poly schedule crosses the
same targets on the same trajectories' seeds).

Escalation B' (registered here before any B' data): per (cell, eps), rerun the
30-seed batch at T_j = 3 x forecast x 4^j for j = 1, 2, ... until the batch
crosses eps or j = 4; report the first-crossing T (an empirical self-consistent
sample size for the theorem's schedule shape) alongside the Option-B floors.
Agreement is then assessed at the first-crossing batches. eta continues to
follow (52a) exactly at each T_j; nothing else changes.

## Provenance check (E1, 2026-07-10): implemented rate vs eq. 52a

Recomputing eta = c1 log^3(T)/((1-gamma) T mu_min) with c1 = 1 for all ten
Option-B batches and comparing against the alpha recorded in the manifests:
ratio = 1.000000 for every batch (the 0.5 clip fired on four eps=0.15 batches
exactly as documented above). The censoring outcome is therefore a property of
the theorem's rate as written, not an implementation artifact.

DISAMBIGUATION: the rate here is Theorem 4 / eq. (52a) of Li, Cai, Chen, Wei,
Chi (arXiv:2102.06548v4; Operations Research 72(1), 2024) — the asynchronous
(1-gamma)^4 refinement. It is NOT the constant rate of Li, Wei, Chi, Gu, Chen
(arXiv:2006.03041, Theorem 1), which reads eta = c1/log(|S||A|T/delta) *
min{(1-gamma)^4 eps^2 / gamma^2, 1/t_mix} and belongs to the earlier
(1-gamma)^5 analysis; that form was this project's superseded placeholder and
appears nowhere in the executed runs.
