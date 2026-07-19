# Skew analysis — EXPLORATORY mu_min exponent sweep (supersedes the
single-level slice below; registered slice retained for the record)

q in {0.20, 0.10, 0.05, 0.02, 0.01} x 9 instances at (N=500, k=10,
p=0.05), N*k fixed; mu_min exact per point (range ~2 decades).
Exponent = slope of log D vs log mu_min; 95% bootstrap CI over instances.

| eps | exponent | 95% CI | points | censored |
|---|---|---|---|---|
| 0.3 | -0.666 | [-0.683, -0.648] | 45 | 0 |
| 0.15 | -0.650 | [-0.679, -0.626] | 45 | 0 |
| 0.08 | -0.612 | [-0.628, -0.595] | 45 | 0 |
| 0.04 | -0.619 | [-0.642, -0.596] | 45 | 0 |

Reference exponents: 0 = table-size-only scaling; -1 = pure 1/mu_min scaling. EXPLORATORY (post-registration extension).

---

# Skew-slice discrimination (Stage 7.1)

Cell (N=500, k=10, p=0.05); mu_min uniform = 2.000e-04, skewed q=0.02 = 6.373e-06 (1.50 decades); N*k identical by construction.

| eps | D uniform | D skewed | ratio | implied mu_min exponent |
|---|---|---|---|---|
| 0.3 | 3.689e+05 | 2.533e+06 | 6.9x | -0.56 |
| 0.15 | 1.610e+06 | 1.105e+07 | 6.9x | -0.56 |
| 0.08 | 7.025e+06 | 4.306e+07 | 6.1x | -0.53 |
| 0.04 | 3.065e+07 | 1.879e+08 | 6.1x | -0.53 |

Median implied exponent: -0.54 (-1 = pure 1/mu_min scaling; 0 = table-size scaling).

Reading (corrected): this slice separates the predictors -- difficulty
follows the rarest pair's visit share, not the table size -- but the
measured dependence is far shallower than 1/mu_min: the pooled exponent
is ~ -0.62 (per-eps -0.666/-0.650/-0.612/-0.619), with every CI
excluding BOTH 0 and -1. Rarity genuinely costs, at roughly an inverse
square root of mu_min rather than the bound's full inverse. Moreover
the pooled value is an average over a curve, not a law: the EXPLORATORY
local-exponent analysis (docs/drift_analysis.md) rejects a single power
law outright -- adjacent-segment CIs are non-overlapping on the
starvation branch, steepening monotonically from ~ -0.33 near uniform
toward the bound's -1 at extreme rarity. Branch note: q = 0.2 lies past
the uniform point (q = 1/k = 0.1) and starves the OTHER nine actions --
the rarest-pair identity switches -- so it is a labeled second branch,
never folded into the starvation curve.
