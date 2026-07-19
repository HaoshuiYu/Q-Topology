# EXPLORATORY — local-exponent drift on both dials

Not covered by the frozen registration; presented alongside, never
within, the confirmatory results. Machinery: same pooling as the
registered global theta fit (scripts/global_theta_fit.py); paired
per-instance segment slopes; cluster bootstrap over instances
(B = 4000, seeded), never iid rows. Zero censored rows in either
sweep (asserted).

If difficulty followed a power law with the bound's stated exponent,
the local log-log slope between adjacent dial settings would be flat
at that value everywhere. It is not, on either dial.

## Horizon dial (7 cells x 4 eps; gamma in {0.45, 0.5, 0.6, 0.7, 0.85})

theta_local = dlogD / dlog(1/(1-gamma)) per cell and eps.

| segment | pooled [95% CI] | eps 0.3 | eps 0.15 | eps 0.08 | eps 0.04 |
|---|---|---|---|---|---|
| 0.45->0.5 | +0.382 [+0.170, +0.595] | +0.17 [+0.00,+0.51] | +0.85 [+0.51,+1.19] | +0.34 [+0.00,+0.85] | +0.17 [+0.00,+0.51] |
| 0.5->0.6 | +0.635 [+0.490, +0.762] | +0.58 [+0.36,+0.80] | +0.65 [+0.51,+0.87] | +0.80 [+0.65,+0.94] | +0.51 [+0.29,+0.73] |
| 0.6->0.7 | +1.126 [+0.774, +1.491] | +1.52 [+1.07,+1.97] | +1.24 [+0.84,+1.63] | +0.90 [+0.45,+1.41] | +0.84 [+0.62,+1.07] |
| 0.7->0.85 | +4.660 [+4.479, +4.835] | +5.00 [+4.83,+5.16] | +5.00 [+4.81,+5.16] | +4.67 [+4.48,+4.86] | +3.97 [+3.71,+4.25] |

Shallow across the benign range; crosses the bound's stated theta = 4
only on the final (0.7 -> 0.85) segment. This is also the resolution
of the pooled-across-gamma holdout strain recorded in
docs/theta_profile.md: no constant exponent fits a curve. The
registered exclusion statement (docs/theta_profile.md) is unchanged
by this analysis and stands on its own footing.

## Rarity dial (9 instances x 4 eps; starvation branch q in {0.01, 0.02, 0.05, 0.1})

b_local = dlogD / dlog(mu_min) between adjacent skew levels, using
each instance's exact mu_min. BRANCH NOTE (structural, precedes the
numbers): q is one action's probability; with k = 10, q = 0.1 IS the
uniform policy. Decreasing q starves the designated action's pairs.
Increasing q past uniform starves the other nine actions instead, and
the identity of the rarest pair switches to a physically different
bottleneck (mu_min ~ 1.21e-4 there vs uniform's 2.0e-4). The
0.1 -> 0.2 segment is therefore a second branch of the difficulty
surface, reported separately below and never folded into the
starvation curve. It is a branch switch, not a counterexample.

| segment | pooled [95% CI] | eps 0.3 | eps 0.15 | eps 0.08 | eps 0.04 |
|---|---|---|---|---|---|
| q 0.1->0.05 | -0.326 [-0.357, -0.291] | -0.30 [-0.35,-0.26] | -0.34 [-0.39,-0.31] | -0.32 [-0.37,-0.26] | -0.34 [-0.40,-0.28] |
| q 0.05->0.02 | -0.754 [-0.782, -0.724] | -0.80 [-0.84,-0.75] | -0.78 [-0.83,-0.72] | -0.75 [-0.79,-0.71] | -0.69 [-0.72,-0.66] |
| q 0.02->0.01 | -0.847 [-0.885, -0.800] | -0.92 [-1.02,-0.80] | -0.85 [-0.92,-0.78] | -0.76 [-0.82,-0.71] | -0.86 [-0.94,-0.78] |

Adjacent starved-branch CIs non-overlapping: True.
A single power law in mu_min is rejected; the pooled ~ -0.62 of the
registered-template skew analysis is an average over a curve, not a
law. Monotone steepening toward the bound's -1 at extreme rarity.

Second branch (q 0.1 -> 0.2): pooled -0.573 [-0.657, -0.491] — a different physical
bottleneck, labeled and kept separate.

## Reading

Both dials show one signature: the local exponent approaches the
bound's stated value only as its own dial is pushed toward the
pathological limit. The stated exponents are asymptotes of the local
law, not its operating values. Figure: fig6b_local_exponents
(results/figures/*.png, paper_assets/figures/*.pdf).
